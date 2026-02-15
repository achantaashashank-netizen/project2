// --- Standings ---

export interface TeamStanding {
  rank: number;
  team_id: number;
  team_name: string;
  team_abbreviation: string;
  wins: number;
  losses: number;
  win_pct: number;
  games_back: number;
  home_record: string;
  road_record: string;
  last_10: string;
  streak: string;
  conference: string;
}

export interface StandingsResponse {
  east: TeamStanding[];
  west: TeamStanding[];
  fetched_at: string;
}

// --- Team Stats ---

export interface TeamStats {
  team_id: number;
  team_name: string;
  team_abbreviation: string;
  conference: string;
  ppg: number;
  opp_ppg: number;
  rpg: number;
  apg: number;
  plus_minus: number;
  win_pct: number;
  wins: number;
  losses: number;
  recent_form: string;
}

export interface TeamStatsResponse {
  teams: TeamStats[];
  fetched_at: string;
}

// --- News ---

export interface NewsArticle {
  id: string;
  headline: string;
  description: string;
  published_at: string;
  source: string;
  category: string;
  link: string;
}

export interface InjuryReport {
  player_name: string;
  team_name: string;
  team_abbreviation: string;
  status: string;
  injury_type: string;
  details: string;
  updated_at: string;
}

export interface NewsResponse {
  articles: NewsArticle[];
  injuries: InjuryReport[];
  fetched_at: string;
}

// --- Prediction / Bracket ---

export interface PlayoffTeam {
  seed: number;
  team_name: string;
  team_abbreviation: string;
  wins: number;
  losses: number;
  reasoning: string;
}

export interface BracketMatchup {
  matchup_id: string;
  seed_higher: number;
  team_higher: string;
  abbrev_higher: string;
  seed_lower: number;
  team_lower: string;
  abbrev_lower: string;
  predicted_winner: string;
  predicted_series: string;
  confidence: 'high' | 'medium' | 'low';
  reasoning: string;
}

export interface FinalsMatchup {
  matchup_id: string;
  east_team: string;
  east_abbrev: string;
  west_team: string;
  west_abbrev: string;
  predicted_winner: string;
  predicted_series: string;
  confidence: 'high' | 'medium' | 'low';
  reasoning: string;
}

export interface ConferenceBracket {
  first_round: BracketMatchup[];
  second_round: BracketMatchup[];
  conference_finals: BracketMatchup[];
  champion: string;
}

export interface Champion {
  team_name: string;
  team_abbreviation: string;
  conference: string;
  seed: number;
  detailed_reasoning: string;
  key_factors: string[];
  risk_factors: string[];
}

export interface PredictionResponse {
  generated_at: string;
  cached: boolean;
  east_playoff_teams: PlayoffTeam[];
  west_playoff_teams: PlayoffTeam[];
  bracket: {
    east: ConferenceBracket;
    west: ConferenceBracket;
    nba_finals: FinalsMatchup;
  };
  champion: Champion;
  data_summary?: {
    standings_as_of: string;
    top_injuries_considered: string[];
    total_teams_analyzed: number;
  };
  model_info?: Record<string, unknown>;
}
