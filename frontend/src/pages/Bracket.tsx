import { useEffect, useState } from 'react';
import { nbaApi } from '../api/nba';
import type { PredictionResponse } from '../types';
import BracketView from '../components/BracketView';
import ChampionCard from '../components/ChampionCard';
import LoadingSpinner from '../components/LoadingSpinner';
import './Bracket.css';

export default function Bracket() {
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [initialChecked, setInitialChecked] = useState(false);

  useEffect(() => {
    checkCache();
  }, []);

  const checkCache = async () => {
    const cached = await nbaApi.getCachedPrediction();
    if (cached) {
      setPrediction(cached);
    }
    setInitialChecked(true);
  };

  const handleRefresh = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await nbaApi.predict(true);
      setPrediction(result);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } }; message?: string })
        ?.response?.data?.detail ?? (err as { message?: string })?.message ?? 'Prediction failed. Check the backend logs.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bracket-page">
      <div className="bracket-page-header">
        <div>
          <h1>2025-26 NBA Playoff Predictor</h1>
          <p className="bracket-subtitle">
            AI-powered bracket predictions using live stats, news, and injury data
          </p>
        </div>
        <div className="bracket-controls">
          <button
            className="btn-refresh"
            onClick={handleRefresh}
            disabled={loading}
          >
            {loading ? (
              <>
                <span className="btn-spinner" />
                Analyzing...
              </>
            ) : (
              <>🔄 Refresh Predictions</>
            )}
          </button>
          {prediction && (
            <span className="last-updated">
              {prediction.cached ? 'Cached · ' : ''}
              {new Date(prediction.generated_at).toLocaleString()}
            </span>
          )}
        </div>
      </div>

      {error && (
        <div className="bracket-error">
          <strong>Error:</strong> {error}
        </div>
      )}

      {loading && (
        <LoadingSpinner message="Claude is analyzing 30 teams, standings, stats, and injuries... (~15-30 seconds)" />
      )}

      {!loading && !prediction && initialChecked && (
        <div className="bracket-empty">
          <div className="bracket-empty-icon">🏀</div>
          <h2>No Predictions Yet</h2>
          <p>
            Click <strong>Refresh Predictions</strong> to generate Claude's full
            playoff bracket analysis. It will pull live stats, news, and injury
            reports and take about 15-30 seconds.
          </p>
          <button className="btn-refresh large" onClick={handleRefresh}>
            Generate Predictions
          </button>
        </div>
      )}

      {!loading && prediction && (
        <div className="bracket-content">
          {prediction.data_summary && (
            <div className="data-summary">
              <span>📊 {prediction.data_summary.total_teams_analyzed} teams analyzed</span>
              {prediction.data_summary.top_injuries_considered?.length > 0 && (
                <span>
                  🚑 Key injuries factored: {prediction.data_summary.top_injuries_considered.join(', ')}
                </span>
              )}
            </div>
          )}

          <ChampionCard champion={prediction.champion} />
          <BracketView prediction={prediction} />

          <div className="seedings-section">
            <div className="seedings-grid">
              <div className="seedings-conf">
                <h3 className="seedings-title east">Eastern Conference Seeds</h3>
                {prediction.east_playoff_teams?.map((t) => (
                  <div key={t.seed} className="seed-row">
                    <span className="seed-num">#{t.seed}</span>
                    <span className="seed-abbrev">{t.team_abbreviation}</span>
                    <span className="seed-name">{t.team_name}</span>
                    <span className="seed-record">{t.wins}-{t.losses}</span>
                  </div>
                ))}
              </div>
              <div className="seedings-conf">
                <h3 className="seedings-title west">Western Conference Seeds</h3>
                {prediction.west_playoff_teams?.map((t) => (
                  <div key={t.seed} className="seed-row">
                    <span className="seed-num">#{t.seed}</span>
                    <span className="seed-abbrev">{t.team_abbreviation}</span>
                    <span className="seed-name">{t.team_name}</span>
                    <span className="seed-record">{t.wins}-{t.losses}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
