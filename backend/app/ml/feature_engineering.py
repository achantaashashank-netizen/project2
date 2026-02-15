"""
Builds feature vectors from live team stats for ML prediction.
"""
from typing import Any

FEATURE_COLS = [
    "seed_diff",
    "win_pct_diff",
    "ppg_diff",
    "opp_ppg_diff",
    "net_rating_diff",
    "home_court_advantage",
    "recent_form_higher",
    "recent_form_lower",
]


def _form_to_float(form_str: str) -> float:
    """Converts recent form string like 'WWLWWLWLWW' to win rate 0.0-1.0."""
    if not form_str:
        return 0.5
    wins = form_str.count("W")
    return wins / max(len(form_str), 1)


def build_team_stats_map(data: dict[str, Any]) -> dict[str, dict]:
    """
    Returns dict mapping team_abbreviation -> stats dict from live collected data.
    """
    teams = data.get("team_stats", {}).get("teams", [])
    result: dict[str, dict] = {}
    for t in teams:
        abbrev = t.get("team_abbreviation", "")
        if abbrev:
            result[abbrev] = {
                "team_name": t.get("team_name", ""),
                "win_pct": float(t.get("win_pct", 0)),
                "ppg": float(t.get("ppg", 0)),
                "opp_ppg": float(t.get("opp_ppg", 0)),
                "plus_minus": float(t.get("plus_minus", 0)),
                "wins": int(t.get("wins", 0)),
                "losses": int(t.get("losses", 0)),
                "recent_form": str(t.get("recent_form", "")),
                "conference": t.get("conference", ""),
            }
    return result


def build_matchup_features(
    higher_abbrev: str,
    lower_abbrev: str,
    higher_seed: int,
    lower_seed: int,
    stats_map: dict[str, dict],
) -> list[float]:
    """
    Builds the differential feature vector for a matchup.
    Returns list in same order as FEATURE_COLS.
    """
    h = stats_map.get(higher_abbrev, {})
    l = stats_map.get(lower_abbrev, {})

    return [
        float(lower_seed - higher_seed),                           # seed_diff
        h.get("win_pct", 0.5) - l.get("win_pct", 0.5),           # win_pct_diff
        h.get("ppg", 110.0) - l.get("ppg", 110.0),               # ppg_diff
        h.get("opp_ppg", 110.0) - l.get("opp_ppg", 110.0),       # opp_ppg_diff
        h.get("plus_minus", 0.0) - l.get("plus_minus", 0.0),     # net_rating_diff
        1.0,                                                        # home_court_advantage
        _form_to_float(h.get("recent_form", "")),                  # recent_form_higher
        _form_to_float(l.get("recent_form", "")),                  # recent_form_lower
    ]
