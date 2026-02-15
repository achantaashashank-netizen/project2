from datetime import datetime
from typing import Any

import httpx

ESPN_NEWS_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news"
ESPN_INJURIES_URL = "https://site.api.espn.com/apis/v2/sports/basketball/nba/injuries"


async def get_nba_news(limit: int = 20) -> list[dict[str, Any]]:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(ESPN_NEWS_URL, params={"limit": limit})
            response.raise_for_status()
            data = response.json()
    except Exception:
        return []

    articles = []
    for item in data.get("articles", []):
        articles.append(
            {
                "id": item.get("dataSourceIdentifier", ""),
                "headline": item.get("headline", ""),
                "description": item.get("description", ""),
                "published_at": item.get("published", ""),
                "source": "ESPN",
                "category": "news",
                "link": item.get("links", {}).get("web", {}).get("href", ""),
            }
        )
    return articles


async def get_injury_report() -> list[dict[str, Any]]:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(ESPN_INJURIES_URL)
            response.raise_for_status()
            data = response.json()
    except Exception:
        return []

    injuries = []
    for team_entry in data.get("injuries", []):
        team_name = team_entry.get("team", {}).get("displayName", "")
        team_abbrev = team_entry.get("team", {}).get("abbreviation", "")
        for player_entry in team_entry.get("injuries", []):
            athlete = player_entry.get("athlete", {})
            status = player_entry.get("status", "")
            injury_type = player_entry.get("type", {}).get("description", "")
            detail = player_entry.get("details", {}).get("detail", "")
            injuries.append(
                {
                    "player_name": athlete.get("displayName", ""),
                    "team_name": team_name,
                    "team_abbreviation": team_abbrev,
                    "status": status,
                    "injury_type": injury_type,
                    "details": detail,
                    "updated_at": player_entry.get("date", ""),
                }
            )
    return injuries
