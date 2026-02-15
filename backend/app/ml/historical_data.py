"""
Fetches and caches historical NBA playoff series data for ML training.
Covers seasons 2015-16 through 2023-24 via nba_api.
"""
import time
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"

# Static NBA team ID → abbreviation map (these never change)
NBA_TEAM_ID_TO_ABBREV: dict[int, str] = {
    1610612737: "ATL", 1610612738: "BOS", 1610612739: "CLE",
    1610612740: "NOP", 1610612741: "CHI", 1610612742: "DAL",
    1610612743: "DEN", 1610612744: "GSW", 1610612745: "HOU",
    1610612746: "LAC", 1610612747: "LAL", 1610612748: "MIA",
    1610612749: "MIL", 1610612750: "MIN", 1610612751: "BKN",
    1610612752: "NYK", 1610612753: "ORL", 1610612754: "IND",
    1610612755: "PHI", 1610612756: "PHX", 1610612757: "POR",
    1610612758: "SAC", 1610612759: "SAS", 1610612760: "OKC",
    1610612761: "TOR", 1610612762: "UTA", 1610612763: "MEM",
    1610612764: "WAS", 1610612765: "DET", 1610612766: "CHA",
}
CSV_PATH = DATA_DIR / "historical_playoff_series.csv"

HISTORICAL_SEASONS = [
    "2015-16", "2016-17", "2017-18", "2018-19",
    "2019-20", "2020-21", "2021-22", "2022-23", "2023-24",
]


def _fetch_regular_season_stats(season: str) -> pd.DataFrame:
    from nba_api.stats.endpoints import LeagueDashTeamStats
    stats = LeagueDashTeamStats(
        season=season,
        season_type_all_star="Regular Season",
        per_mode_detailed="PerGame",
        league_id_nullable="00",
        timeout=30,
    )
    return stats.get_data_frames()[0]


def _fetch_playoff_game_log(season: str) -> pd.DataFrame:
    from nba_api.stats.endpoints import LeagueGameLog
    log = LeagueGameLog(
        season=season,
        season_type_all_star="Playoffs",
        direction="ASC",
        timeout=30,
    )
    return log.get_data_frames()[0]


def _fetch_standings(season: str) -> pd.DataFrame:
    from nba_api.stats.endpoints import LeagueStandingsV3
    s = LeagueStandingsV3(
        league_id="00",
        season=season,
        season_type="Regular Season",
        timeout=30,
    )
    return s.get_data_frames()[0]


def _infer_series_from_game_log(log_df: pd.DataFrame) -> list[dict]:
    """
    Groups playoff game log by team-pair and determines series winners
    (first team to 4 wins). Returns list of {winner_id, loser_id} dicts.
    """
    if log_df.empty:
        return []

    series_wins: dict[tuple, dict] = {}

    for _, row in log_df.iterrows():
        team_id = int(row["TEAM_ID"])
        matchup = str(row.get("MATCHUP", ""))
        wl = str(row.get("WL", ""))

        # Parse opponent from matchup string e.g. "BOS vs. MIA" or "BOS @ MIA"
        if " vs. " in matchup:
            parts = matchup.split(" vs. ")
            home_abbrev = parts[0].strip()
            away_abbrev = parts[1].strip() if len(parts) > 1 else ""
        elif " @ " in matchup:
            parts = matchup.split(" @ ")
            home_abbrev = parts[1].strip() if len(parts) > 1 else ""
            away_abbrev = parts[0].strip()
        else:
            continue

        # Use frozenset so (A,B) and (B,A) map to same key
        pair_key = frozenset([home_abbrev, away_abbrev])
        if pair_key not in series_wins:
            series_wins[pair_key] = {}

        team_abbrev = str(row.get("TEAM_ABBREVIATION", ""))
        if team_abbrev not in series_wins[pair_key]:
            series_wins[pair_key][team_abbrev] = {"wins": 0, "team_id": team_id}

        if wl == "W":
            series_wins[pair_key][team_abbrev]["wins"] += 1

    results = []
    for pair_key, teams in series_wins.items():
        abbrevs = list(teams.keys())
        if len(abbrevs) < 2:
            continue
        a, b = abbrevs[0], abbrevs[1]
        wins_a = teams[a]["wins"]
        wins_b = teams[b]["wins"]
        # Series winner must have 4 wins
        if wins_a >= 4:
            results.append({"winner_abbrev": a, "loser_abbrev": b,
                             "winner_id": teams[a]["team_id"], "loser_id": teams[b]["team_id"]})
        elif wins_b >= 4:
            results.append({"winner_abbrev": b, "loser_abbrev": a,
                             "winner_id": teams[b]["team_id"], "loser_id": teams[a]["team_id"]})

    return results


def _build_season_rows(season: str) -> list[dict]:
    """Builds training rows for one season."""
    try:
        reg_stats = _fetch_regular_season_stats(season)
        time.sleep(0.6)
        playoff_log = _fetch_playoff_game_log(season)
        time.sleep(0.6)
        standings_df = _fetch_standings(season)
        time.sleep(0.6)
    except Exception as e:
        print(f"[ML] Warning: failed to fetch {season}: {e}")
        return []

    # Build lookup: abbrev -> stats row using static team ID map
    stats_map: dict[str, dict] = {}
    for _, row in reg_stats.iterrows():
        team_id = int(row.get("TEAM_ID", 0))
        abbrev = NBA_TEAM_ID_TO_ABBREV.get(team_id, "")
        if not abbrev:
            continue
        stats_map[abbrev] = {
            "win_pct": float(row.get("W_PCT", 0)),
            "ppg": float(row.get("PTS", 0)),
            "opp_ppg": float(row.get("OPP_PTS", 0) if "OPP_PTS" in row.index else 0),
            "plus_minus": float(row.get("PLUS_MINUS", 0)),
        }

    # Build seed lookup: abbrev -> seed using static team ID map
    seed_map: dict[str, int] = {}
    for _, row in standings_df.iterrows():
        team_id = int(row.get("TeamID", 0))
        seed = int(row.get("PlayoffRank", 0))
        abbrev = NBA_TEAM_ID_TO_ABBREV.get(team_id, "")
        if abbrev:
            seed_map[abbrev] = seed

    # Get series results
    series_list = _infer_series_from_game_log(playoff_log)

    rows = []
    for s in series_list:
        w = s["winner_abbrev"]
        l = s["loser_abbrev"]
        if w not in stats_map or l not in stats_map:
            continue

        seed_w = seed_map.get(w, 8)
        seed_l = seed_map.get(l, 8)

        # Higher seed = lower number
        if seed_w <= seed_l:
            higher_abbrev, lower_abbrev = w, l
            higher_stats, lower_stats = stats_map[w], stats_map[l]
            higher_seed, lower_seed = seed_w, seed_l
            higher_seed_won = 1
        else:
            higher_abbrev, lower_abbrev = l, w
            higher_stats, lower_stats = stats_map[l], stats_map[w]
            higher_seed, lower_seed = seed_l, seed_w
            higher_seed_won = 0

        rows.append({
            "season": season,
            "higher_abbrev": higher_abbrev,
            "lower_abbrev": lower_abbrev,
            "higher_seed": higher_seed,
            "lower_seed": lower_seed,
            "seed_diff": lower_seed - higher_seed,
            "win_pct_diff": higher_stats["win_pct"] - lower_stats["win_pct"],
            "ppg_diff": higher_stats["ppg"] - lower_stats["ppg"],
            "opp_ppg_diff": higher_stats["opp_ppg"] - lower_stats["opp_ppg"],
            "net_rating_diff": higher_stats["plus_minus"] - lower_stats["plus_minus"],
            "home_court_advantage": 1.0,
            "higher_seed_won": higher_seed_won,
        })

    return rows


def fetch_or_load_historical_data() -> pd.DataFrame:
    """
    Returns historical playoff series DataFrame.
    Loads from CSV if available; otherwise fetches from nba_api and saves.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if CSV_PATH.exists():
        print("[ML] Loading historical data from cache...")
        return pd.read_csv(CSV_PATH)

    print("[ML] Fetching historical playoff data from NBA API (one-time)...")
    all_rows = []
    for season in HISTORICAL_SEASONS:
        print(f"[ML]   Fetching {season}...")
        rows = _build_season_rows(season)
        all_rows.extend(rows)
        print(f"[ML]   Got {len(rows)} series for {season}")

    df = pd.DataFrame(all_rows)
    if not df.empty:
        df.to_csv(CSV_PATH, index=False)
        print(f"[ML] Saved {len(df)} series rows to {CSV_PATH}")
    else:
        print("[ML] Warning: no historical data collected")

    return df
