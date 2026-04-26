// src/api/client.js
import axios from 'axios';

const BASE = 'http://localhost:8000/api';

const api = axios.create({ baseURL: BASE, timeout: 600000 });

export const graphAPI = {
  getGraph: (limit = 80) => api.get(`/graph/?limit=${limit}&include_disputed=true`),
  search:   (q, limit = 20) => api.get(`/graph/search?q=${encodeURIComponent(q)}&limit=${limit}`),
};

export const relatedAPI = {
  get: (claimId) => api.get(`/graph/related/${claimId}`),
};

export const ingestAPI = {
  ingest: (body) => api.post('/ingest/', body),
};

export const queryAPI = {
  ask:      (body) => api.post('/query/', body),
  insights: ()     => api.get('/query/insights'),
};

export const healthAPI = {
  get:      () => api.get('/health/'),
  maintain: () => api.post('/health/maintain'),
};

export const debugAPI = {
  status: () => api.get('/debug/status'),
};

export const workspaceAPI = {
  list:    ()           => api.get('/debug/workspaces'),
  create:  (body)       => api.post('/debug/workspaces', body),
  switch:  (db_name)    => api.post('/debug/workspaces/switch', { db_name }),
  delete:  (db_name)    => api.delete(`/debug/workspaces/${db_name}`),
};

export default api;
