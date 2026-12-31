const API_BASE = import.meta.env.VITE_CHRONOGRAPH_API || 'http://127.0.0.1:8000';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || data.error || `HTTP ${res.status}`);
  }
  return data;
}

export const chronographClient = {
  getHealth: () => request('/api/health'),
  getSystemStatus: () => request('/api/system/status'),
  getSources: (origin) => request(origin ? `/api/sources?origin=${encodeURIComponent(origin)}` : '/api/sources'),
  getGraph: ({ q = '', from = '', to = '' } = {}) => {
    const params = new URLSearchParams();
    if (q) params.set('q', q);
    if (from) params.set('from', from);
    if (to) params.set('to', to);
    const qs = params.toString();
    return request(`/api/graph${qs ? `?${qs}` : ''}`);
  },
  getAudit: () => request('/api/audit'),
  getCommunities: () => request('/api/communities'),
  getTimeTravel: (dateA, dateB) =>
    request(`/api/timetravel/compare?date_a=${encodeURIComponent(dateA)}&date_b=${encodeURIComponent(dateB)}`),
  getDecisions: () => request('/api/decisions'),
  getContradictions: () => request('/api/contradictions'),
  getAnalytics: () => request('/api/analytics'),
  askQuestion: (payload) =>
    request('/api/ask', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  resetChat: (sessionId) =>
    request('/api/reset-chat', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId }),
    }),
  reingestDemo: () =>
    request('/api/ingest', {
      method: 'POST',
    }),
  ingestCustomRecords: (records, replaceDemo = false) =>
    request('/api/ingest/records', {
      method: 'POST',
      body: JSON.stringify({ records, replace_demo: replaceDemo }),
    }),
};
