const API_BASE = import.meta.env.VITE_API_URL || '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

export const api = {
  getHcps: () => request('/hcps'),
  getInteractions: (hcpId) =>
    request(hcpId ? `/interactions?hcp_id=${hcpId}` : '/interactions'),
  createInteraction: (data) =>
    request('/interactions', { method: 'POST', body: JSON.stringify(data) }),
  updateInteraction: (id, data) =>
    request(`/interactions/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  chat: (message, sessionId, repName) =>
    request('/chat', {
      method: 'POST',
      body: JSON.stringify({ message, session_id: sessionId, rep_name: repName }),
    }),
  invokeTool: (toolName, payload) =>
    request(`/tools/${toolName}`, { method: 'POST', body: JSON.stringify(payload) }),
  health: () => request('/health'),
};
