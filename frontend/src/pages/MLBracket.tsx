import { useEffect, useState } from 'react';
import { mlNbaApi } from '../api/mlNba';
import type { PredictionResponse } from '../types';
import BracketView from '../components/BracketView';
import ChampionCard from '../components/ChampionCard';
import LoadingSpinner from '../components/LoadingSpinner';
import './MLBracket.css';

interface MLPredictionResponse extends PredictionResponse {
  model_info?: {
    type: string;
    training_seasons: number;
    nlp_engine: string;
    features: string[];
  };
}

export default function MLBracket() {
  const [prediction, setPrediction] = useState<MLPredictionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [initialChecked, setInitialChecked] = useState(false);

  useEffect(() => {
    checkCache();
  }, []);

  const checkCache = async () => {
    const cached = await mlNbaApi.getCachedMLPrediction();
    if (cached) {
      setPrediction(cached as MLPredictionResponse);
    }
    setInitialChecked(true);
  };

  const handleRefresh = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await mlNbaApi.predictML(true);
      setPrediction(result as MLPredictionResponse);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } }; message?: string })
          ?.response?.data?.detail ??
        (err as { message?: string })?.message ??
        'ML Prediction failed. Check the backend logs.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bracket-page ml-bracket-page">
      <div className="bracket-page-header">
        <div>
          <h1>
            2025-26 NBA Playoff Predictor{' '}
            <span className="ml-badge">ML + NLP</span>
          </h1>
          <p className="bracket-subtitle">
            Random Forest trained on 9 seasons of playoff history · VADER sentiment analysis on live news &amp; injuries
          </p>
        </div>
        <div className="bracket-controls">
          <button
            className="btn-refresh ml-btn"
            onClick={handleRefresh}
            disabled={loading}
          >
            {loading ? (
              <>
                <span className="btn-spinner" />
                Training &amp; Predicting...
              </>
            ) : (
              <>🤖 Run ML Prediction</>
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

      {prediction?.model_info && (
        <div className="ml-model-info">
          <span>Model: {prediction.model_info.type}</span>
          <span>Trained on: {prediction.model_info.training_seasons} seasons</span>
          <span>NLP: {prediction.model_info.nlp_engine}</span>
          <span>Features: {prediction.model_info.features.join(', ')}</span>
        </div>
      )}

      {error && (
        <div className="bracket-error">
          <strong>Error:</strong> {error}
        </div>
      )}

      {loading && (
        <LoadingSpinner message="Fetching 9 seasons of playoff history, training Random Forest, and running NLP analysis... (~10-20 seconds on first run)" />
      )}

      {!loading && !prediction && initialChecked && (
        <div className="bracket-empty">
          <div className="bracket-empty-icon">🤖</div>
          <h2>No ML Predictions Yet</h2>
          <p>
            Click <strong>Run ML Prediction</strong> to train the model on historical
            playoff data and generate predictions using live stats + NLP sentiment analysis.
            First run downloads data and trains (~10-20 seconds).
          </p>
          <button className="btn-refresh ml-btn large" onClick={handleRefresh}>
            Train &amp; Predict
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
