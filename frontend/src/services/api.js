import axios from 'axios';

const RAW_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

const API_BASE_URL = String(RAW_BASE_URL).replace(/\/+$/, '');

export function isMockApiMode() {
  const forcedMode = (import.meta.env.VITE_AUTH_MODE || '').trim().toLowerCase();
  if (forcedMode === 'cookie') return true;
  if (forcedMode === 'bearer') return false;
  return (
    (API_BASE_URL.endsWith('/api') && !API_BASE_URL.endsWith('/api/v1')) ||
    API_BASE_URL.includes(':8001')
  );
}

export function isRealBackendMode() {
  return !isMockApiMode();
}

const SESSION_STORAGE_KEY = 'stylesense.auth.session';
const LEGACY_TOKEN_STORAGE_KEY = 'stylesense_access_token';
let inMemoryAccessToken = null;
let inMemoryExpiresAt = null;

function readSessionStorage() {
  if (typeof window === 'undefined' || !window.sessionStorage) return null;
  try {
    const raw = window.sessionStorage.getItem(SESSION_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed.token === 'string' && parsed.token.trim()) {
        return {
          token: parsed.token.trim(),
          expiresAt:
            typeof parsed.expiresAt === 'number' ? parsed.expiresAt : null,
        };
      }
    }
    const legacy = window.sessionStorage.getItem(LEGACY_TOKEN_STORAGE_KEY);
    if (legacy && legacy.trim()) {
      return { token: legacy.trim(), expiresAt: null };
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
      window.sessionStorage.removeItem(LEGACY_TOKEN_STORAGE_KEY);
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
      window.sessionStorage.setItem(LEGACY_TOKEN_STORAGE_KEY, cleanToken);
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

export function getStoredAccessToken() {
  if (isMockApiMode()) return '';
  return getAccessToken() || '';
}

export function setStoredAccessToken(token) {
  if (isMockApiMode()) return;
  setAccessToken(token);
}

export function clearStoredAccessToken() {
  clearAccessToken();
}

export function extractApiError(
  error,
  fallbackMessage = 'Request failed. Please try again.'
) {
  if (!error) return fallbackMessage;
  if (error.isMockError && error.message) return error.message;

  const data = error.response?.data;
  const validationMsg =
    Array.isArray(data?.errors) && data.errors[0]?.msg
      ? String(data.errors[0].msg).replace(/^Value error,\s*/i, '').trim()
      : '';
  const serverMessage =
    data?.detail || validationMsg || data?.message || data?.error || '';

  if (serverMessage) return String(serverMessage);
  if (error.code === 'ECONNABORTED') {
    return 'The request timed out while waiting for the StyleSense server. If the service was waking up, please retry in a moment.';
  }
  if (error.code === 'ERR_NETWORK' || !error.response) {
    return 'Unable to reach the StyleSense backend server. Ensure the API server is running and try again.';
  }
  return fallbackMessage;
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  withCredentials: isMockApiMode(),
  headers: {
    'Content-Type': 'application/json',
  },
});

let unauthorizedHandler = null;

export function registerUnauthorizedHandler(handler) {
  unauthorizedHandler = typeof handler === 'function' ? handler : null;
  return () => {
    if (unauthorizedHandler === handler) {
      unauthorizedHandler = null;
    }
  };
}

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
  '/auth/forgot-password',
  '/auth/reset-password',
  '/users/me',
];

apiClient.interceptors.request.use((config) => {
  if (!isMockApiMode()) {
    const token = getAccessToken();
    if (token) {
      config.headers = config.headers || {};
      if (!config.headers.Authorization) {
        config.headers.Authorization = `Bearer ${token}`;
      }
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
      const hadActiveToken = Boolean(getAccessToken()) || isMockApiMode();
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
