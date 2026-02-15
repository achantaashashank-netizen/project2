import axios from 'axios';
import type { PredictionResponse } from '../types';

const ML_API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// Separate client with longer timeout for ML (model training can take time on first run)
const mlApiClient = axios.create({
  baseURL: ML_API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 300000, // 5 minutes
});

export const mlNbaApi = {
  predictML: async (forceRefresh = false): Promise<PredictionResponse> => {
    const res = await mlApiClient.post('/api/predict/ml', { force_refresh: forceRefresh });
    return res.data;
  },

  getCachedMLPrediction: async (): Promise<PredictionResponse | null> => {
    try {
      const res = await mlApiClient.get('/api/predict/ml/cached');
      return res.data;
    } catch {
      return null;
    }
  },
};
