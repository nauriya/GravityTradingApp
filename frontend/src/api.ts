const API_BASE = import.meta.env.VITE_API_BASE || '';

async function request<T = any>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  health: () => request('/api/health'),
  dashboard: () => request('/api/dashboard'),
  marketIntelligence: () => request('/api/market-intelligence'),
  sectors: (horizon = 'DEFAULT', group = 'ALL', emergingOnly = false) =>
    request(`/api/sectors?horizon=${encodeURIComponent(horizon)}&group=${encodeURIComponent(group)}&emerging_only=${emergingOnly}`),
  sectorDetail: (slug: string) => request(`/api/sectors/${encodeURIComponent(slug)}`),
  sectorWeights: () => request('/api/sector-weights'),
  updateSectorWeights: (body: any) => request('/api/sector-weights', { method: 'PUT', body: JSON.stringify(body) }),
  stocks: (params?: { sector_slug?: string; tag?: string; search?: string }) => {
    const qs = new URLSearchParams();
    if (params?.sector_slug) qs.set('sector_slug', params.sector_slug);
    if (params?.tag) qs.set('tag', params.tag);
    if (params?.search) qs.set('search', params.search);
    const s = qs.toString();
    return request(`/api/stocks${s ? `?${s}` : ''}`);
  },
  stockResearch: (symbol: string, horizonGroup = 'MEDIUM') =>
    request(`/api/stocks/${encodeURIComponent(symbol)}?horizon_group=${encodeURIComponent(horizonGroup)}`),
  recommendations: (params?: { horizon?: string; classification?: string; status?: string; include_paper?: boolean }) => {
    const qs = new URLSearchParams();
    if (params?.horizon) qs.set('horizon', params.horizon);
    if (params?.classification) qs.set('classification', params.classification);
    if (params?.status) qs.set('status', params.status);
    if (params?.include_paper) qs.set('include_paper', 'true');
    const s = qs.toString();
    return request(`/api/recommendations${s ? `?${s}` : ''}`);
  },
  generateRecommendation: (body: { symbol: string; horizon: string; is_paper?: boolean }) =>
    request('/api/recommendations/generate', { method: 'POST', body: JSON.stringify(body) }),
  recEvents: (id: number) => request(`/api/recommendations/${id}/events`),
  positionSize: (body: { entry_price: number; stop_loss: number; max_allocation_pct?: number }) =>
    request('/api/risk/position-size', { method: 'POST', body: JSON.stringify(body) }),
  myStocks: () => request('/api/my-stocks'),
  addManualLot: (body: any) => request('/api/my-stocks/lots', { method: 'POST', body: JSON.stringify(body) }),
  recordManualExit: (lotId: number, body: any) =>
    request(`/api/my-stocks/lots/${lotId}/exits`, { method: 'POST', body: JSON.stringify(body) }),
  deleteManualLot: (lotId: number) => request(`/api/my-stocks/lots/${lotId}`, { method: 'DELETE' }),
  evaluateMyStocks: () => request('/api/my-stocks/evaluate', { method: 'POST' }),
  watchlist: () => request('/api/watchlist'),
  addWatchlist: (body: any) => request('/api/watchlist', { method: 'POST', body: JSON.stringify(body) }),
  deleteWatchlist: (id: number) => request(`/api/watchlist/${id}`, { method: 'DELETE' }),
  alerts: () => request('/api/alerts'),
  markAlertRead: (id: number) => request(`/api/alerts/${id}/read`, { method: 'POST' }),
  markAllAlertsRead: () => request('/api/alerts/mark-all-read', { method: 'POST' }),
  runMonitoring: () => request('/api/monitoring/run', { method: 'POST' }),
  regenerateBriefing: (type: string) => request(`/api/briefings/${type}`, { method: 'POST' }),
  analytics: () => request('/api/analytics'),
  backtests: () => request('/api/backtests'),
  runBacktest: (body: any) => request('/api/backtests/run', { method: 'POST', body: JSON.stringify(body) }),
  chatHistory: () => request('/api/chat/history'),
  sendChat: (query: string) => request('/api/chat', { method: 'POST', body: JSON.stringify({ query }) }),
  settings: () => request('/api/settings'),
  updateSettings: (body: any) => request('/api/settings', { method: 'PUT', body: JSON.stringify(body) }),
};
