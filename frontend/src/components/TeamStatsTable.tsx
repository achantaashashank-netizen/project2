import { useState } from 'react';
import type { TeamStats } from '../types';
import './TeamStatsTable.css';

interface TeamStatsTableProps {
  teams: TeamStats[];
}

type SortKey = 'win_pct' | 'ppg' | 'opp_ppg' | 'plus_minus' | 'rpg' | 'apg';

export default function TeamStatsTable({ teams }: TeamStatsTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>('win_pct');
  const [sortAsc, setSortAsc] = useState(false);

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(key === 'opp_ppg'); // opp_ppg: lower is better → default asc
    }
  };

  const sorted = [...teams].sort((a, b) => {
    const diff = (a[sortKey] as number) - (b[sortKey] as number);
    return sortAsc ? diff : -diff;
  });

  const colHeader = (label: string, key: SortKey, title?: string) => (
    <th
      onClick={() => handleSort(key)}
      className={`sortable ${sortKey === key ? 'sorted' : ''}`}
      title={title}
    >
      {label} {sortKey === key ? (sortAsc ? '↑' : '↓') : ''}
    </th>
  );

  return (
    <div className="stats-card">
      <div className="stats-header">
        <h3>Team Statistics</h3>
        <span className="stats-subtitle">Click column header to sort</span>
      </div>
      <div className="table-wrapper">
        <table className="stats-table">
          <thead>
            <tr>
              <th>Team</th>
              <th>Conf</th>
              <th>W-L</th>
              {colHeader('WIN%', 'win_pct', 'Win percentage')}
              {colHeader('PPG', 'ppg', 'Points per game')}
              {colHeader('OppPPG', 'opp_ppg', 'Opponent points per game')}
              {colHeader('+/-', 'plus_minus', 'Net rating')}
              {colHeader('RPG', 'rpg', 'Rebounds per game')}
              {colHeader('APG', 'apg', 'Assists per game')}
              <th>Form</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((team) => (
              <tr key={team.team_id}>
                <td className="team-cell">
                  <span className="abbrev">{team.team_abbreviation}</span>
                  <span className="teamfull">{team.team_name}</span>
                </td>
                <td>
                  <span className={`conf-badge conf-${team.conference?.toLowerCase()}`}>
                    {team.conference}
                  </span>
                </td>
                <td>{team.wins}-{team.losses}</td>
                <td className="num bold">{team.win_pct.toFixed(3)}</td>
                <td className="num">{team.ppg.toFixed(1)}</td>
                <td className="num">{team.opp_ppg > 0 ? team.opp_ppg.toFixed(1) : '—'}</td>
                <td className={`num bold pm ${team.plus_minus >= 0 ? 'pos' : 'neg'}`}>
                  {team.plus_minus >= 0 ? '+' : ''}{team.plus_minus.toFixed(1)}
                </td>
                <td className="num">{team.rpg.toFixed(1)}</td>
                <td className="num">{team.apg.toFixed(1)}</td>
                <td className="form">{team.recent_form || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
