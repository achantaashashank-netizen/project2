import asyncio
from typing import Any

from app.data.nba_stats import get_current_standings, get_all_team_stats
from app.data.espn_news import get_nba_news, get_injury_report
from app.config import get_settings

settings = get_settings()


async def collect_all_data() -> dict[str, Any]:
    """
    Fetch all data sources concurrently.
    Gracefully handles partial failures so predictions still run even if one source is down.
    """
    results = await asyncio.gather(
        get_current_standings(),
        get_all_team_stats(),
        get_nba_news(limit=settings.espn_news_limit),
        get_injury_report(),
        return_exceptions=True,
    )

    standings, team_stats, news, injuries = results

    return {
        "standings": standings if not isinstance(standings, Exception) else {"east": [], "west": []},
        "team_stats": team_stats if not isinstance(team_stats, Exception) else {"teams": []},
        "news": news if not isinstance(news, Exception) else [],
        "injuries": injuries if not isinstance(injuries, Exception) else [],
        "data_quality": {
            "standings_ok": not isinstance(standings, Exception),
            "team_stats_ok": not isinstance(team_stats, Exception),
            "news_ok": not isinstance(news, Exception),
            "injuries_ok": not isinstance(injuries, Exception),
        },
    }
