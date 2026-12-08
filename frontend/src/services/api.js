import axios from 'axios';

const RAW_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

const API_BASE_URL = String(RAW_BASE_URL).replace(/\/+$/, '');

export function isRealBackendMode() {
  return API_BASE_URL.includes('/api/v1') || !API_BASE_URL.includes(':8001');
}

const SESSION_STORAGE_KEY = 'stylesense.auth.session';
let inMemoryAccessToken = null;
let inMemoryExpiresAt = null;

function readSessionStorage() {
  if (typeof window === 'undefined' || !window.sessionStorage) return null;
  try {
    const raw = window.sessionStorage.getItem(SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed.token === 'string' && parsed.token.trim()) {
      return {
        token: parsed.token.trim(),
        expiresAt:
          typeof parsed.expiresAt === 'number' ? parsed.expiresAt : null,
      };
    }
  } catch {
    // Ignore storage read failures in private/restricted contexts
  }
  return null;
}

export function clearAccessToken() {
  inMemoryAccessToken = null;
  inMemoryExpiresAt = null;
  if (typeof window !== 'undefined' && window.sessionStorage) {
    try {
      window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
    } catch {
      // Ignore storage removal errors
    }
  }
}

export function setAccessToken(token, expiresInSeconds) {
  const cleanToken = typeof token === 'string' ? token.trim() : '';
  if (!cleanToken) {
    clearAccessToken();
    return;
  }
  const ttlSeconds = Number(expiresInSeconds);
  const expiresAt =
    Number.isFinite(ttlSeconds) && ttlSeconds > 0
      ? Date.now() + ttlSeconds * 1000
      : null;

  inMemoryAccessToken = cleanToken;
  inMemoryExpiresAt = expiresAt;

  if (typeof window !== 'undefined' && window.sessionStorage) {
    try {
      window.sessionStorage.setItem(
        SESSION_STORAGE_KEY,
        JSON.stringify({ token: cleanToken, expiresAt })
      );
    } catch {
      // Fall back to in-memory token if sessionStorage is unavailable
    }
  }
}

export function getAccessToken() {
  if (!inMemoryAccessToken) {
    const stored = readSessionStorage();
    if (stored) {
      inMemoryAccessToken = stored.token;
      inMemoryExpiresAt = stored.expiresAt;
    }
  }

  if (inMemoryExpiresAt && Date.now() >= inMemoryExpiresAt) {
    clearAccessToken();
    return null;
  }

  return inMemoryAccessToken;
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  withCredentials: !isRealBackendMode(),
  headers: {
    'Content-Type': 'application/json',
  },
});

let unauthorizedHandler = null;

/**
 * Register a callback invoked when an authenticated request fails with HTTP 401
 * outside explicit login/registration/bootstrap checks (e.g., expired session).
 */
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = typeof handler === 'function' ? handler : null;
}

const SKIP_EXPIRED_HANDLER_PATHS = [
  '/auth/login',
  '/auth/register',
  '/auth/logout',
  '/auth/profile',
  '/auth/me',
  '/users/me',
];

apiClient.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers = config.headers || {};
    if (!config.headers.Authorization) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const requestUrl = String(error?.config?.url || '');
    const isAuthLifecycleRoute = SKIP_EXPIRED_HANDLER_PATHS.some((path) =>
      requestUrl.includes(path)
    );

    if (status === 401 && !isAuthLifecycleRoute) {
      const hadActiveToken = Boolean(getAccessToken()) || !isRealBackendMode();
      clearAccessToken();
      if (hadActiveToken && unauthorizedHandler) {
        unauthorizedHandler(error);
      }
    }

    return Promise.reject(error);
  }
);

export { API_BASE_URL, apiClient };
export default apiClient;
