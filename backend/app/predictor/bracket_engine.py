import asyncio
from datetime import datetime, timedelta
from typing import Any, Optional

from app.config import get_settings
from app.data.aggregator import collect_all_data
from app.predictor.claude_client import call_claude_for_prediction
from app.predictor.prompt_builder import build_prediction_prompt

settings = get_settings()

# In-memory cache — no database needed
_prediction_cache: Optional[dict[str, Any]] = None
_cache_timestamp: Optional[datetime] = None


def _is_cache_valid() -> bool:
    if _prediction_cache is None or _cache_timestamp is None:
        return False
    ttl = timedelta(minutes=settings.prediction_cache_ttl_minutes)
    return datetime.utcnow() - _cache_timestamp < ttl


async def get_prediction(force_refresh: bool = False) -> dict[str, Any]:
    """
    Returns cached prediction if still valid, otherwise fetches fresh data
    from nba_api + ESPN and calls Claude to generate a new bracket prediction.
    """
    global _prediction_cache, _cache_timestamp

    if not force_refresh and _is_cache_valid():
        return {**_prediction_cache, "cached": True}

    # 1. Collect all live data concurrently
    data = await collect_all_data()

    # 2. Build the structured prompt
    prompt = build_prediction_prompt(data)

    # 3. Call Claude (synchronous SDK wrapped in thread to avoid blocking event loop)
    prediction_json = await asyncio.to_thread(call_claude_for_prediction, prompt)

    # 4. Attach metadata
    key_injuries = [
        f"{i['player_name']} ({i['status']})"
        for i in data.get("injuries", [])
        if i.get("status") == "Out"
    ]
    result = {
        **prediction_json,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "cached": False,
        "data_summary": {
            "standings_as_of": datetime.utcnow().strftime("%Y-%m-%d"),
            "top_injuries_considered": key_injuries[:5],
            "total_teams_analyzed": len(data.get("team_stats", {}).get("teams", [])),
            "data_quality": data.get("data_quality", {}),
        },
    }

    # 5. Store in cache
    _prediction_cache = result
    _cache_timestamp = datetime.utcnow()

    return result


def get_cached_prediction() -> Optional[dict[str, Any]]:
    if _is_cache_valid():
        return {**_prediction_cache, "cached": True}
    return None
