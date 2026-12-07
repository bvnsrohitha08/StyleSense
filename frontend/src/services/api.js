import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

const ACCESS_TOKEN_STORAGE_KEY = 'stylesense_access_token';

/**
 * Explicit separation between real Bearer JWT backend (/api/v1) and
 * standalone development Mock API (/api cookie transport).
 */
export function isMockApiMode() {
  const forcedMode = (import.meta.env.VITE_AUTH_MODE || '').trim().toLowerCase();
  if (forcedMode === 'cookie') return true;
  if (forcedMode === 'bearer') return false;
  const normalized = String(API_BASE_URL).trim().replace(/\/+$/, '');
  return normalized.endsWith('/api') && !normalized.endsWith('/api/v1');
}

export function getStoredAccessToken() {
  if (typeof window === 'undefined' || isMockApiMode()) return '';
  try {
    return window.sessionStorage.getItem(ACCESS_TOKEN_STORAGE_KEY) || '';
  } catch {
    return '';
  }
}

export function setStoredAccessToken(token) {
  if (typeof window === 'undefined' || isMockApiMode()) return;
  try {
    if (token) {
      window.sessionStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, token);
    } else {
      window.sessionStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage unavailability
  }
}

export function clearStoredAccessToken() {
  setStoredAccessToken('');
}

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
 * Compatibility alias used by auth lifecycle components.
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

apiClient.interceptors.request.use((config) => {
  if (!isMockApiMode()) {
    const token = getStoredAccessToken();
    if (token) {
      config.headers = config.headers || {};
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
      if (!isMockApiMode()) {
        clearStoredAccessToken();
      }
      unauthorizedHandler?.(error);
    }

    return Promise.reject(error);
  }
);

export { API_BASE_URL, apiClient };
export default apiClient;
