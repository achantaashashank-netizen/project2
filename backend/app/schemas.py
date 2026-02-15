from typing import Any, Optional
from pydantic import BaseModel


# --- Request ---

class PredictRequest(BaseModel):
    force_refresh: bool = False


# --- Standings ---

class TeamStanding(BaseModel):
    rank: int
    team_id: int
    team_name: str
    team_abbreviation: str
    wins: int
    losses: int
    win_pct: float
    games_back: float
    home_record: str
    road_record: str
    last_10: str
    streak: str
    conference: str


class StandingsResponse(BaseModel):
    east: list[TeamStanding]
    west: list[TeamStanding]
    fetched_at: str


# --- Team Stats ---

class TeamStats(BaseModel):
    team_id: int
    team_name: str
    team_abbreviation: str
    conference: str
    ppg: float
    opp_ppg: float
    rpg: float
    apg: float
    plus_minus: float
    win_pct: float
    wins: int
    losses: int
    recent_form: str


class TeamStatsResponse(BaseModel):
    teams: list[TeamStats]
    fetched_at: str


# --- News ---

class NewsArticle(BaseModel):
    id: str
    headline: str
    description: str
    published_at: str
    source: str
    category: str
    link: str


class InjuryReport(BaseModel):
    player_name: str
    team_name: str
    team_abbreviation: str
    status: str
    injury_type: str
    details: str
    updated_at: str


class NewsResponse(BaseModel):
    articles: list[NewsArticle]
    injuries: list[InjuryReport]
    fetched_at: str


# --- Predictions (loose — Claude output can vary) ---

class PredictResponse(BaseModel):
    generated_at: str
    cached: bool
    east_playoff_teams: list[dict[str, Any]]
    west_playoff_teams: list[dict[str, Any]]
    bracket: dict[str, Any]
    champion: dict[str, Any]
    data_summary: Optional[dict[str, Any]] = None
