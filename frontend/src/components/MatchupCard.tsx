import type { BracketMatchup } from '../types';
import './MatchupCard.css';

interface MatchupCardProps {
  matchup: BracketMatchup;
  round?: string;
}

const confidenceBadge: Record<string, string> = {
  high: 'badge-high',
  medium: 'badge-med',
  low: 'badge-low',
};

export default function MatchupCard({ matchup, round }: MatchupCardProps) {
  const { team_higher, abbrev_higher, seed_higher, team_lower, abbrev_lower, seed_lower,
    predicted_winner, predicted_series, confidence, reasoning } = matchup;

  const higherWins = predicted_winner === team_higher || predicted_winner === abbrev_higher;

  return (
    <div className="matchup-card">
      {round && <div className="matchup-round">{round}</div>}
      <div className="matchup-teams">
        <div className={`matchup-team ${higherWins ? 'winner' : 'loser'}`}>
          <span className="seed">#{seed_higher}</span>
          <span className="team-abbrev">{abbrev_higher}</span>
          <span className="team-name-full">{team_higher}</span>
          {higherWins && <span className="winner-icon">✓</span>}
        </div>
        <div className="matchup-vs">VS</div>
        <div className={`matchup-team ${!higherWins ? 'winner' : 'loser'}`}>
          <span className="seed">#{seed_lower}</span>
          <span className="team-abbrev">{abbrev_lower}</span>
          <span className="team-name-full">{team_lower}</span>
          {!higherWins && <span className="winner-icon">✓</span>}
        </div>
      </div>
      <div className="matchup-footer">
        <span className="series-pred">Prediction: {predicted_series}</span>
        <span className={`confidence-badge ${confidenceBadge[confidence] || ''}`}>
          {confidence}
        </span>
      </div>
      {reasoning && <p className="matchup-reasoning">{reasoning}</p>}
    </div>
  );
}
