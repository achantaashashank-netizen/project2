import type { PredictionResponse, BracketMatchup, FinalsMatchup } from '../types';
import './BracketView.css';

interface BracketViewProps {
  prediction: PredictionResponse;
}

function FinalsCard({ finals }: { finals: FinalsMatchup }) {
  const eastWins = finals.predicted_winner === finals.east_team || finals.predicted_winner === finals.east_abbrev;

  return (
    <div className="finals-card">
      <div className="finals-label">NBA Finals</div>
      <div className="finals-team">
        <span className={`ft-conf conf-east`}>East</span>
        <span className={`ft-abbrev ${eastWins ? 'winner' : 'loser'}`}>{finals.east_abbrev}</span>
        <span className="ft-fullname">{finals.east_team}</span>
        {eastWins && <span className="ft-check">🏆</span>}
      </div>
      <div className="finals-vs">vs</div>
      <div className="finals-team">
        <span className={`ft-conf conf-west`}>West</span>
        <span className={`ft-abbrev ${!eastWins ? 'winner' : 'loser'}`}>{finals.west_abbrev}</span>
        <span className="ft-fullname">{finals.west_team}</span>
        {!eastWins && <span className="ft-check">🏆</span>}
      </div>
      <div className="finals-footer">
        <strong>{finals.predicted_winner}</strong> in {finals.predicted_series}
      </div>
      <p className="finals-reasoning">{finals.reasoning}</p>
    </div>
  );
}

function RoundSection({ title, matchups }: { title: string; matchups: BracketMatchup[] }) {
  if (!matchups || matchups.length === 0) return null;
  return (
    <div className="round-section">
      <h4 className="round-title">{title}</h4>
      <div className="round-matchups">
        {matchups.map((m) => (
          <MiniMatchup key={m.matchup_id} matchup={m} />
        ))}
      </div>
    </div>
  );
}

function MiniMatchup({ matchup }: { matchup: BracketMatchup }) {
  const { team_higher, abbrev_higher, seed_higher, team_lower, abbrev_lower, seed_lower,
    predicted_winner, predicted_series, confidence } = matchup;

  const higherWins = predicted_winner === team_higher || predicted_winner === abbrev_higher;

  const badgeClass = confidence === 'high' ? 'badge-h' : confidence === 'medium' ? 'badge-m' : 'badge-l';

  return (
    <div className="mini-matchup">
      <div className={`mm-team ${higherWins ? 'mm-winner' : 'mm-loser'}`}>
        <span className="mm-seed">#{seed_higher}</span>
        <span className="mm-abbrev">{abbrev_higher}</span>
        <span className="mm-fullname">{team_higher}</span>
        {higherWins && <span className="mm-tick">✓</span>}
      </div>
      <div className={`mm-team ${!higherWins ? 'mm-winner' : 'mm-loser'}`}>
        <span className="mm-seed">#{seed_lower}</span>
        <span className="mm-abbrev">{abbrev_lower}</span>
        <span className="mm-fullname">{team_lower}</span>
        {!higherWins && <span className="mm-tick">✓</span>}
      </div>
      <div className="mm-footer">
        <span className="mm-series">{predicted_series}</span>
        <span className={`mm-badge ${badgeClass}`}>{confidence}</span>
      </div>
    </div>
  );
}

export default function BracketView({ prediction }: BracketViewProps) {
  const { bracket } = prediction;
  if (!bracket) return null;

  const { east, west, nba_finals } = bracket;

  return (
    <div className="bracket-view">
      <div className="bracket-conference">
        <h3 className="conf-header east">Eastern Conference</h3>
        <RoundSection title="First Round" matchups={east?.first_round} />
        <RoundSection title="Semifinals" matchups={east?.second_round} />
        <RoundSection title="Conference Finals" matchups={east?.conference_finals} />
        {east?.champion && (
          <div className="conf-champ">
            <span className="conf-champ-label">East Champion</span>
            <span className="conf-champ-team">{east.champion}</span>
          </div>
        )}
      </div>

      <div className="bracket-finals">
        {nba_finals && <FinalsCard finals={nba_finals} />}
      </div>

      <div className="bracket-conference">
        <h3 className="conf-header west">Western Conference</h3>
        <RoundSection title="First Round" matchups={west?.first_round} />
        <RoundSection title="Semifinals" matchups={west?.second_round} />
        <RoundSection title="Conference Finals" matchups={west?.conference_finals} />
        {west?.champion && (
          <div className="conf-champ">
            <span className="conf-champ-label">West Champion</span>
            <span className="conf-champ-team">{west.champion}</span>
          </div>
        )}
      </div>
    </div>
  );
}
