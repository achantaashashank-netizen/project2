import type { Champion } from '../types';
import './ChampionCard.css';

interface ChampionCardProps {
  champion: Champion;
}

export default function ChampionCard({ champion }: ChampionCardProps) {
  return (
    <div className="champion-card">
      <div className="champion-header">
        <div className="trophy">🏆</div>
        <div className="champion-info">
          <div className="champion-label">Predicted NBA Champion</div>
          <div className="champion-name">{champion.team_name}</div>
          <div className="champion-meta">
            {champion.conference} Conference · Seed #{champion.seed}
          </div>
        </div>
        <div className="champion-abbrev">{champion.team_abbreviation}</div>
      </div>

      <p className="champion-reasoning">{champion.detailed_reasoning}</p>

      <div className="champion-factors">
        <div className="factors-col">
          <h4 className="factors-title green">Key Strengths</h4>
          <ul>
            {champion.key_factors?.map((f, i) => (
              <li key={i} className="factor-item green-dot">{f}</li>
            ))}
          </ul>
        </div>
        <div className="factors-col">
          <h4 className="factors-title red">Risk Factors</h4>
          <ul>
            {champion.risk_factors?.map((f, i) => (
              <li key={i} className="factor-item red-dot">{f}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
