const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export function getToken() { return localStorage.getItem('token'); }
export function setAuth(token, user) { localStorage.setItem('token', token); localStorage.setItem('user', JSON.stringify(user)); }
export function clearAuth() { localStorage.removeItem('token'); localStorage.removeItem('user'); }
export function getUser() { try { return JSON.parse(localStorage.getItem('user')); } catch { return null; } }

export async function api(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  if (!res.ok) throw new Error(data?.detail || 'Request failed');
  return data;
}
