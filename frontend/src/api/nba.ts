import apiClient from './client';
import type {
  StandingsResponse,
  TeamStatsResponse,
  NewsResponse,
  PredictionResponse,
} from '../types';

export const nbaApi = {
  getStandings: async (): Promise<StandingsResponse> => {
    const res = await apiClient.get('/api/standings');
    return res.data;
  },

  getTeamStats: async (): Promise<TeamStatsResponse> => {
    const res = await apiClient.get('/api/team-stats');
    return res.data;
  },

  getNews: async (): Promise<NewsResponse> => {
    const res = await apiClient.get('/api/news');
    return res.data;
  },

  predict: async (forceRefresh = false): Promise<PredictionResponse> => {
    const res = await apiClient.post('/api/predict', { force_refresh: forceRefresh });
    return res.data;
  },

  getCachedPrediction: async (): Promise<PredictionResponse | null> => {
    try {
      const res = await apiClient.get('/api/predict/cached');
      return res.data;
    } catch {
      return null; // 404 means no cache yet
    }
  },
};
