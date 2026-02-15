import type { InjuryReport } from '../types';
import './InjuryBanner.css';

interface InjuryBannerProps {
  injuries: InjuryReport[];
}

const statusColor: Record<string, string> = {
  Out: '#f44336',
  'Day-To-Day': '#ff9800',
  Questionable: '#ffc107',
  IR: '#f44336',
};

export default function InjuryBanner({ injuries }: InjuryBannerProps) {
  const significant = injuries.filter((i) =>
    ['Out', 'Day-To-Day', 'Questionable', 'IR'].includes(i.status)
  );

  if (significant.length === 0) return null;

  return (
    <div className="injury-banner">
      <span className="injury-label">Injuries</span>
      <div className="injury-scroll">
        {significant.map((inj, idx) => (
          <div key={idx} className="injury-item">
            <span
              className="injury-status"
              style={{ color: statusColor[inj.status] || '#aaa' }}
            >
              {inj.status}
            </span>
            <span className="injury-name">{inj.player_name}</span>
            <span className="injury-team">({inj.team_abbreviation})</span>
            {inj.injury_type && (
              <span className="injury-type">· {inj.injury_type}</span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
