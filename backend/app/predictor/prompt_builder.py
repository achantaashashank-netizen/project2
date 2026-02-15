from typing import Any


def build_prediction_prompt(data: dict[str, Any]) -> str:
    standings = data.get("standings", {})
    team_stats = data.get("team_stats", {}).get("teams", [])
    news = data.get("news", [])
    injuries = data.get("injuries", [])

    east_text = _format_standings(standings.get("east", []))
    west_text = _format_standings(standings.get("west", []))
    stats_text = _format_team_stats(team_stats)
    injury_text = _format_injuries(injuries)
    news_text = "\n".join(f"- {a['headline']}" for a in news[:10]) or "  No recent news available."

    prompt = f"""You are an expert NBA analyst with deep knowledge of team performance, player dynamics, and playoff trends.
Your task is to predict the complete 2025-26 NBA Playoff bracket based on current season data.

Today's Date: February 15, 2026.
There are approximately 25-30 games remaining per team in the regular season.

=== CURRENT NBA STANDINGS ===

EASTERN CONFERENCE (Top 6 qualify directly, 7-10 play-in):
{east_text}

WESTERN CONFERENCE (Top 6 qualify directly, 7-10 play-in):
{west_text}

=== TEAM STATISTICS (Season Per-Game Averages) ===
{stats_text}

=== SIGNIFICANT INJURY REPORT ===
{injury_text}

=== RECENT NBA NEWS ===
{news_text}

=== YOUR TASK ===

Based on ALL the data above, predict the complete NBA playoff bracket.

RULES:
1. Seeds 1-6: Direct qualifiers. Seeds 7-10: Play-In Tournament (predict outcomes for seeds 7 & 8).
2. First Round matchups: 1v8, 2v7, 3v6, 4v5 (best-of-7).
3. Advance winners through Second Round → Conference Finals → NBA Finals.
4. For every series: predict the winner, series length (e.g. "4-2"), and confidence level.
5. Confidence: "high" = clear favorite, "medium" = competitive, "low" = coin flip.
6. Factor in injuries, recent form, home court advantage, and team depth.

CRITICAL: Respond with ONLY valid JSON. No markdown, no code blocks, no text outside the JSON.

The JSON must exactly match this schema:
{{
  "east_playoff_teams": [
    {{"seed": 1, "team_name": "...", "team_abbreviation": "...", "wins": 0, "losses": 0, "reasoning": "1-2 sentences"}}
  ],
  "west_playoff_teams": [
    {{"seed": 1, "team_name": "...", "team_abbreviation": "...", "wins": 0, "losses": 0, "reasoning": "1-2 sentences"}}
  ],
  "bracket": {{
    "east": {{
      "first_round": [
        {{
          "matchup_id": "east_r1_1",
          "seed_higher": 1, "team_higher": "...", "abbrev_higher": "...",
          "seed_lower": 8, "team_lower": "...", "abbrev_lower": "...",
          "predicted_winner": "...", "predicted_series": "4-X",
          "confidence": "high", "reasoning": "2-3 sentences"
        }}
      ],
      "second_round": [
        {{
          "matchup_id": "east_r2_1",
          "seed_higher": 1, "team_higher": "...", "abbrev_higher": "...",
          "seed_lower": 4, "team_lower": "...", "abbrev_lower": "...",
          "predicted_winner": "...", "predicted_series": "4-X",
          "confidence": "high", "reasoning": "2-3 sentences"
        }}
      ],
      "conference_finals": [
        {{
          "matchup_id": "ecf",
          "seed_higher": 1, "team_higher": "...", "abbrev_higher": "...",
          "seed_lower": 2, "team_lower": "...", "abbrev_lower": "...",
          "predicted_winner": "...", "predicted_series": "4-X",
          "confidence": "medium", "reasoning": "2-3 sentences"
        }}
      ],
      "champion": "..."
    }},
    "west": {{
      "first_round": [...],
      "second_round": [...],
      "conference_finals": [...],
      "champion": "..."
    }},
    "nba_finals": {{
      "matchup_id": "finals",
      "east_team": "...", "east_abbrev": "...",
      "west_team": "...", "west_abbrev": "...",
      "predicted_winner": "...", "predicted_series": "4-X",
      "confidence": "medium", "reasoning": "3-4 sentences"
    }}
  }},
  "champion": {{
    "team_name": "...",
    "team_abbreviation": "...",
    "conference": "East",
    "seed": 1,
    "detailed_reasoning": "3-5 sentence paragraph explaining why this team wins the championship",
    "key_factors": ["factor 1", "factor 2", "factor 3"],
    "risk_factors": ["risk 1", "risk 2"]
  }}
}}"""
    return prompt


def _format_standings(teams: list) -> str:
    if not teams:
        return "  No standings data available."
    lines = []
    for t in teams[:12]:
        name = t.get("team_name", "Unknown")
        w = t.get("wins", 0)
        l = t.get("losses", 0)
        pct = t.get("win_pct", 0)
        l10 = t.get("last_10", "?")
        streak = t.get("streak", "?")
        lines.append(f"  #{t.get('rank', '?'):>2} {name:<30} {w}-{l} ({pct:.3f})  L10: {l10}  {streak}")
    return "\n".join(lines)


def _format_team_stats(teams: list) -> str:
    if not teams:
        return "  No team stats available."
    lines = ["  {:<30} {:>5} {:>6} {:>5} {:>6} {:>6}".format(
        "Team", "PPG", "OppPPG", "+/-", "W%", "Conf"
    )]
    lines.append("  " + "-" * 62)
    for t in teams[:20]:
        lines.append(
            "  {:<30} {:>5.1f} {:>6.1f} {:>+5.1f} {:>6.3f} {:>6}".format(
                t.get("team_name", ""),
                t.get("ppg", 0),
                t.get("opp_ppg", 0),
                t.get("plus_minus", 0),
                t.get("win_pct", 0),
                t.get("conference", ""),
            )
        )
    return "\n".join(lines)


def _format_injuries(injuries: list) -> str:
    significant = [
        i for i in injuries
        if i.get("status") in ("Out", "Day-To-Day", "Questionable", "IR")
    ]
    if not significant:
        return "  No major injuries currently reported."
    lines = []
    for inj in significant[:25]:
        lines.append(
            f"  {inj.get('player_name', 'Unknown'):<25} "
            f"({inj.get('team_abbreviation', '?')})  "
            f"{inj.get('status', '?')}  -  {inj.get('injury_type', '')} {inj.get('details', '')}"
        )
    return "\n".join(lines)
