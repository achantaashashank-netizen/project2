import asyncio
from datetime import datetime
from typing import Any

from app.config import get_settings
from app.ml.historical_data import NBA_TEAM_ID_TO_ABBREV

settings = get_settings()


def _fetch_standings_sync() -> dict:
    from nba_api.stats.endpoints import LeagueStandingsV3

    standings = LeagueStandingsV3(
        league_id="00",
        season="2025-26",
        season_type="Regular Season",
        timeout=settings.nba_api_timeout,
    )
    df = standings.get_data_frames()[0]
    records = df.to_dict(orient="records")

    east, west = [], []
    for r in records:
        conf = r.get("Conference", "")
        team = {
            "rank": int(r.get("PlayoffRank", 0)),
            "team_id": int(r.get("TeamID", 0)),
            "team_name": f"{r.get('TeamCity', '')} {r.get('TeamName', '')}".strip(),
            "team_abbreviation": r.get("TeamSlug", "").upper(),
            "wins": int(r.get("WINS", 0)),
            "losses": int(r.get("LOSSES", 0)),
            "win_pct": float(r.get("WinPCT", 0)),
            "games_back": float(r.get("ConferenceGamesBack", 0) or 0),
            "home_record": r.get("HOME", ""),
            "road_record": r.get("ROAD", ""),
            "last_10": r.get("L10", ""),
            "streak": str(r.get("CurrentStreak", "")),
            "conference": conf,
        }
        if conf == "East":
            east.append(team)
        elif conf == "West":
            west.append(team)

    east.sort(key=lambda x: x["rank"])
    west.sort(key=lambda x: x["rank"])
    return {"east": east, "west": west}


async def get_current_standings() -> dict[str, Any]:
    data = await asyncio.to_thread(_fetch_standings_sync)
    data["fetched_at"] = datetime.utcnow().isoformat() + "Z"
    return data


def _fetch_team_stats_sync() -> list[dict]:
    from nba_api.stats.endpoints import LeagueDashTeamStats

    stats = LeagueDashTeamStats(
        season="2025-26",
        season_type_all_star="Regular Season",
        per_mode_detailed="PerGame",
        league_id_nullable="00",
        timeout=settings.nba_api_timeout,
    )
    df = stats.get_data_frames()[0]

    # Fetch opponent PPG separately (not in base measure)
    opp_pts_map: dict[int, float] = {}
    try:
        import time
        time.sleep(0.3)
        opp_stats = LeagueDashTeamStats(
            season="2025-26",
            season_type_all_star="Regular Season",
            per_mode_detailed="PerGame",
            league_id_nullable="00",
            measure_type_detailed_defense="Opponent",
            timeout=settings.nba_api_timeout,
        )
        opp_df = opp_stats.get_data_frames()[0]
        for _, row in opp_df.iterrows():
            opp_pts_map[int(row["TEAM_ID"])] = float(row.get("OPP_PTS", 0))
    except Exception:
        pass

    records = df.to_dict(orient="records")
    for r in records:
        r["OPP_PTS"] = opp_pts_map.get(int(r.get("TEAM_ID", 0)), 0.0)
    return records


def _fetch_game_log_sync() -> Any:
    from nba_api.stats.endpoints import LeagueGameLog

    log = LeagueGameLog(
        season="2025-26",
        season_type_all_star="Regular Season",
        direction="DESC",
        timeout=settings.nba_api_timeout,
    )
    return log.get_data_frames()[0]


async def get_all_team_stats() -> dict[str, Any]:
    records, log_df = await asyncio.gather(
        asyncio.to_thread(_fetch_team_stats_sync),
        asyncio.to_thread(_fetch_game_log_sync),
    )

    # Build recent form lookup: last 10 games per team
    form_map: dict[int, str] = {}
    if log_df is not None and not log_df.empty:
        for team_id in log_df["TEAM_ID"].unique():
            team_games = log_df[log_df["TEAM_ID"] == team_id].head(10)
            form_map[int(team_id)] = "".join(str(w) for w in team_games["WL"].tolist())

    # Determine conference via standings (fetch once)
    conf_map: dict[int, str] = {}
    try:
        standings_data = await asyncio.to_thread(_fetch_standings_sync)
        for t in standings_data["east"] + standings_data["west"]:
            conf_map[t["team_id"]] = t["conference"]
    except Exception:
        pass

    teams = []
    for r in records:
        team_id = int(r.get("TEAM_ID", 0))
        teams.append(
            {
                "team_id": team_id,
                "team_name": r.get("TEAM_NAME", ""),
                "team_abbreviation": r.get("TEAM_ABBREVIATION", "") or NBA_TEAM_ID_TO_ABBREV.get(team_id, ""),
                "conference": conf_map.get(team_id, ""),
                "ppg": round(float(r.get("PTS", 0)), 1),
                "opp_ppg": round(float(r.get("OPP_PTS", 0) if "OPP_PTS" in r else 0), 1),
                "rpg": round(float(r.get("REB", 0)), 1),
                "apg": round(float(r.get("AST", 0)), 1),
                "plus_minus": round(float(r.get("PLUS_MINUS", 0)), 1),
                "win_pct": round(float(r.get("W_PCT", 0)), 3),
                "wins": int(r.get("W", 0)),
                "losses": int(r.get("L", 0)),
                "recent_form": form_map.get(team_id, ""),
            }
        )

    teams.sort(key=lambda x: x["win_pct"], reverse=True)
    return {"teams": teams, "fetched_at": datetime.utcnow().isoformat() + "Z"}
