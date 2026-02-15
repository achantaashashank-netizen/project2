"""
NLP-based adjustments to win probabilities using VADER sentiment analysis
on news headlines and injury severity scoring.
"""
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()

INJURY_SEVERITY: dict[str, float] = {
    "Out": 1.0,
    "IR": 1.0,
    "Doubtful": 0.75,
    "Questionable": 0.40,
    "Day-To-Day": 0.20,
}

# Max sentiment adjustment: ±4% win probability
SENTIMENT_SCALE = 0.04
# Per-player injury penalty: 3% per "Out" player, capped at 12%
INJURY_PENALTY_PER_PLAYER = 0.03
INJURY_PENALTY_CAP = 0.12


def score_news_for_teams(
    articles: list[dict],
    team_names: list[str],
    team_abbreviations: list[str],
) -> dict[str, float]:
    """
    Returns dict mapping team_abbreviation -> sentiment adjustment [-0.04, +0.04].
    Positive = favorable news, negative = unfavorable.
    """
    name_to_abbr = dict(zip(team_names, team_abbreviations))
    raw_scores: dict[str, list[float]] = {abbr: [] for abbr in team_abbreviations}

    for article in articles:
        text = f"{article.get('headline', '')} {article.get('description', '')}"
        for name, abbr in name_to_abbr.items():
            # Match by team name (e.g. "Celtics") or abbreviation (e.g. "BOS")
            name_parts = name.split()  # match any word in team name
            matched = (
                abbr.lower() in text.lower()
                or any(part.lower() in text.lower() for part in name_parts if len(part) > 3)
            )
            if matched:
                compound = _analyzer.polarity_scores(text)["compound"]
                raw_scores[abbr].append(compound)

    result: dict[str, float] = {}
    for abbr in team_abbreviations:
        scores = raw_scores[abbr]
        avg = (sum(scores) / len(scores)) if scores else 0.0
        result[abbr] = avg * SENTIMENT_SCALE  # scale to ±0.04

    return result


def compute_injury_penalty(injuries: list[dict], team_abbrev: str) -> float:
    """
    Returns a penalty [0.0, 0.12] to subtract from win probability.
    Based on number and severity of injured players.
    """
    team_injuries = [
        i for i in injuries
        if i.get("team_abbreviation", "") == team_abbrev
    ]
    penalty = 0.0
    for inj in team_injuries:
        severity = INJURY_SEVERITY.get(inj.get("status", ""), 0.0)
        penalty += severity * INJURY_PENALTY_PER_PLAYER

    return min(penalty, INJURY_PENALTY_CAP)


def build_nlp_adjustments(
    articles: list[dict],
    injuries: list[dict],
    team_names: list[str],
    team_abbreviations: list[str],
) -> dict[str, float]:
    """
    Combines sentiment and injury adjustments into a single net delta per team.
    Positive = net boost, negative = net penalty.
    """
    sentiment = score_news_for_teams(articles, team_names, team_abbreviations)
    result: dict[str, float] = {}
    for abbr in team_abbreviations:
        injury_pen = compute_injury_penalty(injuries, abbr)
        result[abbr] = sentiment.get(abbr, 0.0) - injury_pen
    return result
