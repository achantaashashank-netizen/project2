"""
ML prediction orchestration — mirrors bracket_engine.py structure exactly.
Uses Random Forest + VADER NLP instead of Claude.
"""
import asyncio
from datetime import datetime, timedelta
from typing import Any, Optional

from app.config import get_settings
from app.data.aggregator import collect_all_data
from app.ml.bracket_simulator import (
    build_champion_dict,
    select_playoff_seeds,
    simulate_full_bracket,
)
from app.ml.feature_engineering import build_team_stats_map
from app.ml.model_trainer import load_or_train_model
from app.ml.nlp_adjuster import build_nlp_adjustments

settings = get_settings()

_ml_prediction_cache: Optional[dict[str, Any]] = None
_ml_cache_timestamp: Optional[datetime] = None


def _is_ml_cache_valid() -> bool:
    if _ml_prediction_cache is None or _ml_cache_timestamp is None:
        return False
    ttl = timedelta(minutes=settings.prediction_cache_ttl_minutes)
    return datetime.utcnow() - _ml_cache_timestamp < ttl


async def get_ml_prediction(force_refresh: bool = False) -> dict[str, Any]:
    """
    Returns ML-based bracket prediction. Caches for 30 minutes.
    On first call, fetches historical data and trains the model (~10-20s).
    """
    global _ml_prediction_cache, _ml_cache_timestamp

    if not force_refresh and _is_ml_cache_valid():
        return {**_ml_prediction_cache, "cached": True}

    # 1. Collect live NBA data (same aggregator as Claude pipeline)
    data = await collect_all_data()

    # 2. Load or auto-train model (blocking, run in thread)
    model, scaler = await asyncio.to_thread(load_or_train_model)

    # 3. Build team feature map from live stats
    stats_map = build_team_stats_map(data)

    # 4. Compute NLP adjustments (sentiment + injury penalties)
    articles = data.get("news", [])
    injuries = data.get("injuries", [])
    teams = data.get("team_stats", {}).get("teams", [])
    team_abbrevs = [t["team_abbreviation"] for t in teams]
    team_names = [t["team_name"] for t in teams]

    nlp_adjustments = build_nlp_adjustments(articles, injuries, team_names, team_abbrevs)

    # 5. Build name->abbrev map to fix standings using full name e.g. "TIMBERWOLVES" vs "MIN"
    name_to_abbrev = {stats["team_name"].lower(): abbrev for abbrev, stats in stats_map.items()}

    def _normalize_seeds(seeds: list[dict]) -> list[dict]:
        """Replace standings-style abbreviation (e.g. 'TIMBERWOLVES') with stats-style ('MIN')."""
        for s in seeds:
            proper = name_to_abbrev.get(s["team_name"].lower(), "")
            if proper:
                s["team_abbreviation"] = proper
        return seeds

    # 6. Select playoff seeds (top 6 + play-in simulation)
    standings = data.get("standings", {})
    east_seeds, west_seeds = select_playoff_seeds(
        standings, stats_map, model, scaler, nlp_adjustments, injuries
    )
    east_seeds = _normalize_seeds(east_seeds)
    west_seeds = _normalize_seeds(west_seeds)

    # 6. Simulate full bracket
    bracket = simulate_full_bracket(
        east_seeds, west_seeds, stats_map, model, scaler, nlp_adjustments, injuries
    )

    # 7. Determine champion
    finals = bracket["nba_finals"]
    champ_abbrev = finals["predicted_winner_abbrev"]
    champion = build_champion_dict(
        champ_abbrev, stats_map, east_seeds, west_seeds, nlp_adjustments, injuries, model
    )

    # 8. Key injuries for summary
    key_injuries = [
        f"{i['player_name']} ({i['status']})"
        for i in injuries
        if i.get("status") == "Out"
    ]

    result = {
        "east_playoff_teams": east_seeds,
        "west_playoff_teams": west_seeds,
        "bracket": bracket,
        "champion": champion,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "cached": False,
        "data_summary": {
            "standings_as_of": datetime.utcnow().strftime("%Y-%m-%d"),
            "top_injuries_considered": key_injuries[:5],
            "total_teams_analyzed": len(teams),
            "data_quality": data.get("data_quality", {}),
        },
        "model_info": {
            "type": "RandomForest",
            "training_seasons": 9,
            "nlp_engine": "VADER Sentiment",
            "features": [
                "win%", "PPG diff", "OppPPG diff", "net rating",
                "seed diff", "home court", "recent form", "news sentiment", "injury penalty",
            ],
        },
    }

    _ml_prediction_cache = result
    _ml_cache_timestamp = datetime.utcnow()
    return result


def get_cached_ml_prediction() -> Optional[dict[str, Any]]:
    if _is_ml_cache_valid():
        return {**_ml_prediction_cache, "cached": True}
    return None
