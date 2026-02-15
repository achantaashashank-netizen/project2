import { useState } from 'react';
import type { TeamStanding } from '../types';
import './StandingsTable.css';

interface StandingsTableProps {
  east: TeamStanding[];
  west: TeamStanding[];
}

export default function StandingsTable({ east, west }: StandingsTableProps) {
  const [tab, setTab] = useState<'east' | 'west'>('east');
  const teams = tab === 'east' ? east : west;

  return (
    <div className="standings-card">
      <div className="standings-tabs">
        <button
          className={`tab-btn ${tab === 'east' ? 'active' : ''}`}
          onClick={() => setTab('east')}
        >
          Eastern Conference
        </button>
        <button
          className={`tab-btn ${tab === 'west' ? 'active' : ''}`}
          onClick={() => setTab('west')}
        >
          Western Conference
        </button>
      </div>
      <div className="table-wrapper">
        <table className="standings-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Team</th>
              <th>W</th>
              <th>L</th>
              <th>PCT</th>
              <th>GB</th>
              <th>Home</th>
              <th>Away</th>
              <th>L10</th>
              <th>Streak</th>
            </tr>
          </thead>
          <tbody>
            {teams.map((team, idx) => (
              <tr key={team.team_id} className={idx < 6 ? 'playoff' : idx < 8 ? 'playin' : ''}>
                <td className="rank">{team.rank}</td>
                <td className="team-name">
                  <span className="abbrev">{team.team_abbreviation}</span>
                  <span className="fullname">{team.team_name}</span>
                </td>
                <td className="wins">{team.wins}</td>
                <td className="losses">{team.losses}</td>
                <td className="pct">{team.win_pct.toFixed(3)}</td>
                <td>{team.games_back === 0 ? '—' : team.games_back}</td>
                <td>{team.home_record}</td>
                <td>{team.road_record}</td>
                <td>{team.last_10}</td>
                <td className={`streak ${team.streak?.startsWith('W') ? 'w-streak' : 'l-streak'}`}>
                  {team.streak}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="standings-legend">
        <span className="legend-playoff">■ Direct playoff qualifier (1-6)</span>
        <span className="legend-playin">■ Play-In (7-8)</span>
      </div>
    </div>
  );
}
