import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8001/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  withCredentials: true,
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
  '/auth/forgot-password',
  '/auth/reset-password',
  '/users/me',
];

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const requestUrl = String(error?.config?.url || '');
    const isAuthLifecycleRoute = SKIP_EXPIRED_HANDLER_PATHS.some((path) =>
      requestUrl.includes(path)
    );

    if (status === 401 && !isAuthLifecycleRoute && unauthorizedHandler) {
      unauthorizedHandler(error);
    }

    return Promise.reject(error);
  }
);

export { API_BASE_URL, apiClient };
export default apiClient;
