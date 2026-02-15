"""
Simulates the full NBA playoff bracket using ML win probabilities.
Outputs the same JSON schema as the Claude predictor.
"""
from typing import Any

from app.ml.feature_engineering import build_matchup_features


def _clamp(val: float, lo: float = 0.05, hi: float = 0.95) -> float:
    return max(lo, min(hi, val))


def _series_length(win_prob: float) -> str:
    if win_prob >= 0.85:
        return "4-1"
    elif win_prob >= 0.72:
        return "4-2"
    return "4-3"


def _confidence(win_prob: float) -> str:
    if win_prob >= 0.75:
        return "high"
    elif win_prob >= 0.58:
        return "medium"
    return "low"


def _generate_reasoning(
    winner: str,
    loser: str,
    winner_stats: dict,
    loser_stats: dict,
    win_prob: float,
    nlp_delta: float,
    injuries: list[dict],
) -> str:
    net_diff = winner_stats.get("plus_minus", 0) - loser_stats.get("plus_minus", 0)
    wp_diff = winner_stats.get("win_pct", 0) - loser_stats.get("win_pct", 0)
    parts = [
        f"{winner} wins with {win_prob:.0%} model confidence "
        f"(net rating advantage: {net_diff:+.1f}).",
        f"Win percentage differential of {wp_diff:+.3f} favors {winner}.",
    ]
    if nlp_delta > 0.01:
        parts.append("Positive news sentiment provides a marginal boost.")
    elif nlp_delta < -0.01:
        parts.append("Negative press coverage and injury concerns add uncertainty.")
    team_injuries = [
        i for i in injuries
        if i.get("team_abbreviation") in (winner, loser)
        and i.get("status") in ("Out", "IR")
    ]
    if team_injuries:
        names = [i["player_name"] for i in team_injuries[:2]]
        parts.append(f"Notable absences: {', '.join(names)}.")
    return " ".join(parts)


def _predict_series(
    higher_abbrev: str,
    lower_abbrev: str,
    higher_seed: int,
    lower_seed: int,
    stats_map: dict[str, dict],
    model,
    scaler,
    nlp_adjustments: dict[str, float],
    injuries: list[dict],
    matchup_id: str,
) -> dict:
    features = build_matchup_features(
        higher_abbrev, lower_abbrev, higher_seed, lower_seed, stats_map
    )
    import numpy as np
    X = scaler.transform([features])
    prob_higher_wins = float(model.predict_proba(X)[0][1])

    nlp_delta = nlp_adjustments.get(higher_abbrev, 0.0) - nlp_adjustments.get(lower_abbrev, 0.0)
    adjusted_prob = _clamp(prob_higher_wins + nlp_delta)

    if adjusted_prob >= 0.5:
        winner = higher_abbrev
        win_prob = adjusted_prob
    else:
        winner = lower_abbrev
        win_prob = 1.0 - adjusted_prob

    loser = lower_abbrev if winner == higher_abbrev else higher_abbrev
    winner_stats = stats_map.get(winner, {})
    loser_stats = stats_map.get(loser, {})

    reasoning = _generate_reasoning(
        winner, loser, winner_stats, loser_stats,
        win_prob, nlp_delta, injuries
    )

    return {
        "matchup_id": matchup_id,
        "seed_higher": higher_seed,
        "team_higher": stats_map.get(higher_abbrev, {}).get("team_name", higher_abbrev),
        "abbrev_higher": higher_abbrev,
        "seed_lower": lower_seed,
        "team_lower": stats_map.get(lower_abbrev, {}).get("team_name", lower_abbrev),
        "abbrev_lower": lower_abbrev,
        "predicted_winner": stats_map.get(winner, {}).get("team_name", winner),
        "predicted_winner_abbrev": winner,
        "predicted_series": _series_length(win_prob),
        "confidence": _confidence(win_prob),
        "win_probability": round(win_prob, 3),
        "reasoning": reasoning,
    }


def _get_winner_abbrev(matchup: dict) -> str:
    return matchup["predicted_winner_abbrev"]


def _get_winner_seed(matchup: dict) -> int:
    winner = matchup["predicted_winner_abbrev"]
    if winner == matchup["abbrev_higher"]:
        return matchup["seed_higher"]
    return matchup["seed_lower"]


def select_playoff_seeds(
    standings: dict,
    stats_map: dict[str, dict],
    model,
    scaler,
    nlp_adjustments: dict[str, float],
    injuries: list[dict],
) -> tuple[list[dict], list[dict]]:
    """
    Returns (east_seeds_1_to_8, west_seeds_1_to_8).
    Seeds 1-6 qualify directly; 7-10 go through play-in simulation.
    """
    def process_conference(teams: list[dict]) -> list[dict]:
        sorted_teams = sorted(teams, key=lambda t: t["rank"])
        direct = sorted_teams[:6]  # seeds 1-6
        play_in = sorted_teams[6:10]  # seeds 7-10

        if len(play_in) < 4:
            # Fallback: just take what we have
            return [_team_to_seed(t, i + 1) for i, t in enumerate(sorted_teams[:8])]

        # Play-in: seed 7 vs 8, seed 9 vs 10
        s7 = play_in[0]
        s8 = play_in[1]
        s9 = play_in[2]
        s10 = play_in[3]

        a7 = s7["team_abbreviation"].upper()
        a8 = s8["team_abbreviation"].upper()
        a9 = s9["team_abbreviation"].upper()
        a10 = s10["team_abbreviation"].upper()

        m78 = _predict_series(a7, a8, 7, 8, stats_map, model, scaler, nlp_adjustments, injuries, "playin_78")
        w78 = _get_winner_abbrev(m78)
        l78 = a8 if w78 == a7 else a7

        m910 = _predict_series(a9, a10, 9, 10, stats_map, model, scaler, nlp_adjustments, injuries, "playin_910")
        w910 = _get_winner_abbrev(m910)

        # Loser of 7v8 plays winner of 9v10 for the 8 seed
        m_final = _predict_series(l78, w910, 8, 9, stats_map, model, scaler, nlp_adjustments, injuries, "playin_final")
        w_final = _get_winner_abbrev(m_final)

        seed7_abbrev = w78
        seed8_abbrev = w_final

        seeds = [_team_to_seed(t, i + 1) for i, t in enumerate(direct)]

        for abbrev, seed_num in [(seed7_abbrev, 7), (seed8_abbrev, 8)]:
            # Find team in play_in by abbreviation
            for t in play_in:
                if t["team_abbreviation"].upper() == abbrev:
                    seeds.append(_team_to_seed(t, seed_num))
                    break
            else:
                # fallback: use abbreviation
                seeds.append({
                    "seed": seed_num,
                    "team_name": abbrev,
                    "team_abbreviation": abbrev,
                    "wins": 0, "losses": 0,
                    "reasoning": "Play-in qualifier.",
                })

        return sorted(seeds, key=lambda s: s["seed"])

    east_raw = standings.get("east", [])
    west_raw = standings.get("west", [])
    return process_conference(east_raw), process_conference(west_raw)


def _team_to_seed(standing: dict, seed_num: int) -> dict:
    return {
        "seed": seed_num,
        "team_name": standing.get("team_name", ""),
        "team_abbreviation": standing.get("team_abbreviation", "").upper(),
        "wins": standing.get("wins", 0),
        "losses": standing.get("losses", 0),
        "reasoning": (
            f"#{seed_num} seed with {standing.get('wins', 0)}-{standing.get('losses', 0)} record "
            f"({standing.get('win_pct', 0):.3f} win%)."
        ),
    }


def simulate_full_bracket(
    east_seeds: list[dict],
    west_seeds: list[dict],
    stats_map: dict[str, dict],
    model,
    scaler,
    nlp_adjustments: dict[str, float],
    injuries: list[dict],
) -> dict[str, Any]:
    """
    Simulates all rounds and returns the full bracket JSON matching the Claude schema.
    """

    def simulate_round(seeds: list[dict], conf: str, round_name: str) -> tuple[list[dict], list[dict]]:
        """Returns (matchup_list, winner_seeds_list)."""
        matchups = []
        winners = []
        # Pair: 1v8, 2v7, 3v6, 4v5 (first_round), then re-seed
        if len(seeds) >= 8:
            pairs = [(0, 7), (1, 6), (2, 5), (3, 4)]
        elif len(seeds) >= 4:
            pairs = [(0, 3), (1, 2)]
        elif len(seeds) >= 2:
            pairs = [(0, 1)]
        else:
            return [], seeds

        for i, (hi, lo) in enumerate(pairs):
            if hi >= len(seeds) or lo >= len(seeds):
                continue
            h = seeds[hi]
            l = seeds[lo]
            ha = h["team_abbreviation"].upper()
            la = l["team_abbreviation"].upper()
            matchup = _predict_series(
                ha, la,
                h["seed"], l["seed"],
                stats_map, model, scaler, nlp_adjustments, injuries,
                f"{conf}_{round_name}_{i + 1}",
            )
            matchups.append(matchup)
            winner_abbrev = _get_winner_abbrev(matchup)
            winner_seed_num = _get_winner_seed(matchup)
            winner_team = seeds[hi] if winner_abbrev == ha else seeds[lo]
            winners.append({**winner_team, "seed": winner_seed_num})

        return matchups, winners

    def run_conference(seeds: list[dict], conf: str) -> tuple[dict, str]:
        r1_matchups, r1_winners = simulate_round(seeds, conf, "r1")
        r2_matchups, r2_winners = simulate_round(r1_winners, conf, "r2")
        cf_matchups, cf_winners = simulate_round(r2_winners, conf, "cf")
        champion_seed = cf_winners[0] if cf_winners else seeds[0]
        champion_abbrev = champion_seed["team_abbreviation"].upper()
        return {
            "first_round": r1_matchups,
            "second_round": r2_matchups,
            "conference_finals": cf_matchups,
            "champion": stats_map.get(champion_abbrev, {}).get("team_name", champion_abbrev),
        }, champion_abbrev

    east_bracket, east_champ_abbrev = run_conference(east_seeds, "east")
    west_bracket, west_champ_abbrev = run_conference(west_seeds, "west")

    # Finals: east champ has higher seed if east rank ≤ west rank (simplified)
    east_seed_num = next((s["seed"] for s in east_seeds if s["team_abbreviation"].upper() == east_champ_abbrev), 1)
    west_seed_num = next((s["seed"] for s in west_seeds if s["team_abbreviation"].upper() == west_champ_abbrev), 1)

    if east_seed_num <= west_seed_num:
        higher_f, lower_f = east_champ_abbrev, west_champ_abbrev
        higher_s, lower_s = east_seed_num, west_seed_num
    else:
        higher_f, lower_f = west_champ_abbrev, east_champ_abbrev
        higher_s, lower_s = west_seed_num, east_seed_num

    import numpy as np
    features_f = build_matchup_features(higher_f, lower_f, higher_s, lower_s, stats_map)
    X_f = scaler.transform([features_f])
    prob_f = float(model.predict_proba(X_f)[0][1])
    nlp_f = nlp_adjustments.get(higher_f, 0.0) - nlp_adjustments.get(lower_f, 0.0)
    adj_f = _clamp(prob_f + nlp_f)

    if adj_f >= 0.5:
        finals_winner = higher_f
        finals_win_prob = adj_f
    else:
        finals_winner = lower_f
        finals_win_prob = 1.0 - adj_f

    finals_loser = lower_f if finals_winner == higher_f else higher_f
    finals_reasoning = _generate_reasoning(
        finals_winner, finals_loser,
        stats_map.get(finals_winner, {}), stats_map.get(finals_loser, {}),
        finals_win_prob, nlp_f, injuries,
    )

    east_name = stats_map.get(east_champ_abbrev, {}).get("team_name", east_champ_abbrev)
    west_name = stats_map.get(west_champ_abbrev, {}).get("team_name", west_champ_abbrev)

    nba_finals = {
        "matchup_id": "finals",
        "east_team": east_name,
        "east_abbrev": east_champ_abbrev,
        "west_team": west_name,
        "west_abbrev": west_champ_abbrev,
        "predicted_winner": stats_map.get(finals_winner, {}).get("team_name", finals_winner),
        "predicted_winner_abbrev": finals_winner,
        "predicted_series": _series_length(finals_win_prob),
        "confidence": _confidence(finals_win_prob),
        "win_probability": round(finals_win_prob, 3),
        "reasoning": finals_reasoning,
    }

    return {
        "east": east_bracket,
        "west": west_bracket,
        "nba_finals": nba_finals,
    }


def build_champion_dict(
    champ_abbrev: str,
    stats_map: dict[str, dict],
    east_seeds: list[dict],
    west_seeds: list[dict],
    nlp_adjustments: dict[str, float],
    injuries: list[dict],
    model,
) -> dict:
    """Builds the champion summary dict with reasoning."""
    stats = stats_map.get(champ_abbrev, {})
    team_name = stats.get("team_name", champ_abbrev)
    conf = stats.get("conference", "")

    seeds = east_seeds if conf == "East" else west_seeds
    seed_num = next(
        (s["seed"] for s in seeds if s["team_abbreviation"].upper() == champ_abbrev), 1
    )

    # Net rating rank among all teams
    all_teams = sorted(stats_map.values(), key=lambda t: t.get("plus_minus", 0), reverse=True)
    net_rank = next(
        (i + 1 for i, t in enumerate(all_teams) if t.get("team_name") == team_name), 1
    )

    # Win pct rank
    all_by_wp = sorted(stats_map.values(), key=lambda t: t.get("win_pct", 0), reverse=True)
    wp_rank = next(
        (i + 1 for i, t in enumerate(all_by_wp) if t.get("team_name") == team_name), 1
    )

    nlp_val = nlp_adjustments.get(champ_abbrev, 0.0)
    champ_injuries = [
        i for i in injuries
        if i.get("team_abbreviation") == champ_abbrev and i.get("status") in ("Out", "IR")
    ]

    detailed = (
        f"{team_name} emerges as the 2025-26 NBA Champion according to the ML model. "
        f"They finished the regular season ranked #{wp_rank} in win percentage ({stats.get('win_pct', 0):.3f}) "
        f"and #{net_rank} in net rating ({stats.get('plus_minus', 0):+.1f}). "
        f"The Random Forest model identified their combination of offensive efficiency "
        f"({stats.get('ppg', 0):.1f} PPG) and defensive sturdiness ({stats.get('opp_ppg', 0):.1f} OppPPG) "
        f"as the strongest championship profile in the field."
    )
    if nlp_val > 0.01:
        detailed += " Positive news sentiment further reinforces this projection."
    elif nlp_val < -0.01:
        detailed += " Some injury concern was factored in but did not change the model's projection."

    # Feature importances as key factors
    importances = model.feature_importances_
    from app.ml.feature_engineering import FEATURE_COLS
    sorted_features = sorted(zip(FEATURE_COLS, importances), key=lambda x: x[1], reverse=True)
    key_factor_map = {
        "net_rating_diff": f"Elite net rating of {stats.get('plus_minus', 0):+.1f} (#{net_rank} in league)",
        "win_pct_diff": f"Top-{wp_rank} win percentage at {stats.get('win_pct', 0):.3f}",
        "ppg_diff": f"High-powered offense averaging {stats.get('ppg', 0):.1f} PPG",
        "opp_ppg_diff": f"Stout defense holding opponents to {stats.get('opp_ppg', 0):.1f} PPG",
        "seed_diff": "Favorable seeding and home court advantage throughout",
        "home_court_advantage": "Home court advantage in every round",
        "recent_form_higher": "Strong recent form heading into playoffs",
        "recent_form_lower": "Opponents showing signs of fatigue",
    }
    key_factors = [key_factor_map[f] for f, _ in sorted_features[:3]]

    risk_factors = []
    if champ_injuries:
        risk_factors.append(f"Injury concerns: {', '.join(i['player_name'] for i in champ_injuries[:2])}")
    if nlp_val < -0.005:
        risk_factors.append("Negative press sentiment may indicate untracked issues")
    if seed_num > 3:
        risk_factors.append(f"Lower #{seed_num} seed means tougher early matchups")
    if not risk_factors:
        risk_factors.append("Model shows no significant risk factors — clear favorite")

    return {
        "team_name": team_name,
        "team_abbreviation": champ_abbrev,
        "conference": conf,
        "seed": seed_num,
        "detailed_reasoning": detailed,
        "key_factors": key_factors,
        "risk_factors": risk_factors[:2],
    }
