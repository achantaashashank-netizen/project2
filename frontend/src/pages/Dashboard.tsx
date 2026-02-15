import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { nbaApi } from '../api/nba';
import type { StandingsResponse, TeamStatsResponse, NewsResponse } from '../types';
import StandingsTable from '../components/StandingsTable';
import TeamStatsTable from '../components/TeamStatsTable';
import InjuryBanner from '../components/InjuryBanner';
import NewsCard from '../components/NewsCard';
import LoadingSpinner from '../components/LoadingSpinner';
import './Dashboard.css';

export default function Dashboard() {
  const [standings, setStandings] = useState<StandingsResponse | null>(null);
  const [teamStats, setTeamStats] = useState<TeamStatsResponse | null>(null);
  const [newsData, setNewsData] = useState<NewsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [errors, setErrors] = useState<string[]>([]);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    setErrors([]);

    const errs: string[] = [];

    const [s, t, n] = await Promise.allSettled([
      nbaApi.getStandings(),
      nbaApi.getTeamStats(),
      nbaApi.getNews(),
    ]);

    if (s.status === 'fulfilled') setStandings(s.value);
    else errs.push('Failed to load standings');

    if (t.status === 'fulfilled') setTeamStats(t.value);
    else errs.push('Failed to load team stats');

    if (n.status === 'fulfilled') setNewsData(n.value);
    else errs.push('Failed to load news');

    setErrors(errs);
    setLoading(false);
  };

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <div>
          <h1>2025-26 NBA Season Dashboard</h1>
          <p className="dashboard-subtitle">Live standings, stats, and news</p>
        </div>
        <Link to="/bracket" className="btn-primary">
          View Bracket Prediction →
        </Link>
      </div>

      {errors.length > 0 && (
        <div className="error-list">
          {errors.map((e, i) => (
            <div key={i} className="error-item">{e}</div>
          ))}
        </div>
      )}

      {loading ? (
        <LoadingSpinner message="Fetching live NBA data..." />
      ) : (
        <>
          {newsData && newsData.injuries.length > 0 && (
            <InjuryBanner injuries={newsData.injuries} />
          )}

          <div className="dashboard-grid">
            <section className="section-standings">
              <h2 className="section-title">Standings</h2>
              {standings ? (
                <StandingsTable east={standings.east} west={standings.west} />
              ) : (
                <div className="empty-state">No standings data available</div>
              )}
            </section>

            <section className="section-stats">
              <h2 className="section-title">Team Statistics</h2>
              {teamStats ? (
                <TeamStatsTable teams={teamStats.teams} />
              ) : (
                <div className="empty-state">No team stats available</div>
              )}
            </section>
          </div>

          <section className="section-news">
            <h2 className="section-title">Latest NBA News</h2>
            {newsData && newsData.articles.length > 0 ? (
              <div className="news-grid">
                {newsData.articles.map((article) => (
                  <NewsCard key={article.id} article={article} />
                ))}
              </div>
            ) : (
              <div className="empty-state">No news articles available</div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
