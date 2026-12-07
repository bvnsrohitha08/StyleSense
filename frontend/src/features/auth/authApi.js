import apiClient, {
  clearStoredAccessToken,
  getStoredAccessToken,
  isMockApiMode,
  setStoredAccessToken,
} from '../../services/api.js';

/**
 * Environment-aligned authentication endpoints.
 * Production backend uses /auth/me (Bearer JWT); Mock API uses /auth/profile (HttpOnly cookies).
 */
export const AUTH_ENDPOINTS = isMockApiMode()
  ? {
      REGISTER: '/auth/register',
      LOGIN: '/auth/login',
      LOGOUT: '/auth/logout',
      PROFILE: import.meta.env.VITE_AUTH_PROFILE_PATH || '/auth/profile',
      FORGOT_PASSWORD: '/auth/forgot-password',
      RESET_PASSWORD: '/auth/reset-password',
    }
  : {
      REGISTER: '/auth/register',
      LOGIN: '/auth/login',
      LOGOUT: '/auth/logout',
      PROFILE: import.meta.env.VITE_AUTH_PROFILE_PATH || '/auth/me',
      FORGOT_PASSWORD: '/auth/forgot-password',
      RESET_PASSWORD: '/auth/reset-password',
    };

/**
 * Explicit development-only client-side mock toggle (disabled by default).
 * Never silently activates when real/mock backend requests fail.
 */
export const isDevAuthMockEnabled = () =>
  import.meta.env.DEV && import.meta.env.VITE_ENABLE_DEV_AUTH_MOCK === 'true';

let devMockUser = null;

function normalizeUser(payload) {
  const candidate = payload?.user || payload?.data?.user || payload?.data || payload;
  if (!candidate || typeof candidate !== 'object' || !candidate.email) {
    return null;
  }
  return {
    id: candidate.id || candidate.user_id || 'user',
    fullName:
      candidate.fullName ||
      candidate.full_name ||
      candidate.name ||
      'StyleSense Member',
    email: candidate.email,
  };
}

function extractValidationDetail(detail) {
  if (typeof detail === 'string') {
    return detail.trim();
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0];
    if (typeof first === 'string') return first.trim();
    if (first && typeof first.msg === 'string') {
      return first.msg.replace(/^Value error,\s*/i, '').trim();
    }
  }
  return '';
}

export function extractAuthError(error, fallbackMessage) {
  if (!error) return fallbackMessage;
  if (error.isMockError && error.message) return error.message;

  const status = error.response?.status;
  const data = error.response?.data;
  const serverMessage =
    data?.message ||
    data?.error ||
    extractValidationDetail(data?.detail) ||
    extractValidationDetail(data?.errors);

  if (status === 401) {
    return (
      serverMessage ||
      'Invalid email or password. Please check your credentials and try again.'
    );
  }
  if (status === 403) {
    return serverMessage || 'Your account does not have permission to continue.';
  }
  if (status === 409) {
    return (
      serverMessage ||
      'Unable to complete registration with the details provided.'
    );
  }
  if (status === 422 && serverMessage) {
    return serverMessage;
  }
  if (status === 429) {
    return 'Too many attempts. Please wait a moment before trying again.';
  }
  if (status && serverMessage) {
    return serverMessage;
  }
  if (error.code === 'ECONNABORTED') {
    return 'The request timed out. Ensure the API server is responding and try again.';
  }
  if (error.code === 'ERR_NETWORK' || !error.response) {
    return 'Unable to reach the StyleSense authentication server. Ensure the API server is running and try again.';
  }
  return fallbackMessage;
}

export async function loginRequest({ email, password }) {
  if (isDevAuthMockEnabled()) {
    devMockUser = {
      id: 'dev-preview-user',
      fullName: 'StyleSense Preview User',
      email: email.trim().toLowerCase(),
    };
    return { user: devMockUser, isMock: true };
  }

  const normalizedEmail = email.trim().toLowerCase();
  const response = await apiClient.post(AUTH_ENDPOINTS.LOGIN, {
    email: normalizedEmail,
    password,
  });

  if (isMockApiMode()) {
    return { user: normalizeUser(response.data), isMock: false };
  }

  const accessToken = response.data?.access_token;
  if (!accessToken) {
    throw new Error('Authentication server did not return an access token.');
  }
  setStoredAccessToken(accessToken);

  const profileRes = await apiClient.get(AUTH_ENDPOINTS.PROFILE);
  return { user: normalizeUser(profileRes.data), isMock: false };
}

export async function registerRequest({ fullName, email, password }) {
  if (isDevAuthMockEnabled()) {
    devMockUser = {
      id: 'dev-preview-user',
      fullName: fullName.trim(),
      email: email.trim().toLowerCase(),
    };
    return { user: devMockUser, isMock: true };
  }

  const normalizedEmail = email.trim().toLowerCase();
  const trimmedName = fullName.trim();

  if (isMockApiMode()) {
    const response = await apiClient.post(AUTH_ENDPOINTS.REGISTER, {
      fullName: trimmedName,
      full_name: trimmedName,
      email: normalizedEmail,
      password,
    });
    return { user: normalizeUser(response.data), isMock: false };
  }

  // Real FastAPI UserRegisterRequest expects { name, email, password } and returns 201
  await apiClient.post(AUTH_ENDPOINTS.REGISTER, {
    name: trimmedName,
    email: normalizedEmail,
    password,
  });

  return loginRequest({ email: normalizedEmail, password });
}

export async function logoutRequest() {
  if (isDevAuthMockEnabled()) {
    devMockUser = null;
    return { isMock: true };
  }

  try {
    if (isMockApiMode() || getStoredAccessToken()) {
      await apiClient.post(AUTH_ENDPOINTS.LOGOUT);
    }
  } finally {
    clearStoredAccessToken();
  }
  return { isMock: false };
}

export async function getCurrentUserRequest() {
  if (isDevAuthMockEnabled()) {
    return { user: devMockUser, isMock: true };
  }

  if (!isMockApiMode() && !getStoredAccessToken()) {
    return { user: null, isMock: false };
  }

  const response = await apiClient.get(AUTH_ENDPOINTS.PROFILE);
  return { user: normalizeUser(response.data), isMock: false };
}

export async function updateProfileRequest({ fullName, email }) {
  if (isMockApiMode() || isDevAuthMockEnabled()) {
    throw new Error('Profile editing is only available against the real FastAPI backend.');
  }
  const payload = {};
  if (fullName !== undefined) payload.name = fullName.trim();
  if (email !== undefined) payload.email = email.trim().toLowerCase();
  const response = await apiClient.put(AUTH_ENDPOINTS.PROFILE, payload);
  return { user: normalizeUser(response.data) };
}

export async function forgotPasswordRequest({ email }) {
  if (isDevAuthMockEnabled()) {
    return {
      message:
        'If an account exists for that email address, password reset instructions have been sent.',
      isMock: true,
    };
  }

  if (!isMockApiMode()) {
    throw new Error(
      'Password reset email delivery is not configured on this backend. Contact your administrator.'
    );
  }

  const response = await apiClient.post(AUTH_ENDPOINTS.FORGOT_PASSWORD, {
    email: email.trim().toLowerCase(),
  });
  return {
    message:
      response.data?.message ||
      'If an account exists for that email address, password reset instructions have been sent.',
    isMock: false,
  };
}

export async function resetPasswordRequest({ token, password }) {
  if (isDevAuthMockEnabled()) {
    if (token === 'expired') {
      const err = new Error(
        'This password reset link has expired. Please request a new one.'
      );
      err.isMockError = true;
      throw err;
    }
    if (token === 'invalid') {
      const err = new Error(
        'This password reset link is invalid. Please request a new one.'
      );
      err.isMockError = true;
      throw err;
    }
    return {
      message:
        'Your password has been updated. You can now sign in with your new password.',
      isMock: true,
    };
  }

  if (!isMockApiMode()) {
    throw new Error('Password reset completion is not configured on this backend.');
  }

  const response = await apiClient.post(AUTH_ENDPOINTS.RESET_PASSWORD, {
    token,
    password,
  });
  return {
    message:
      response.data?.message ||
      'Your password has been updated. You can now sign in with your new password.',
    isMock: false,
  };
}
