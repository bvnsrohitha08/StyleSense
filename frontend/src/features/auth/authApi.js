import apiClient from '../../services/api.js';

/**
 * Provisional Flask REST API contract for Phase 04.
 * Backend auth modules are currently placeholders; these paths align with
 * the approved Flask REST API routes (/api/auth/*).
 */
export const AUTH_ENDPOINTS = {
  REGISTER: '/auth/register',
  LOGIN: '/auth/login',
  LOGOUT: '/auth/logout',
  PROFILE: '/auth/profile',
  FORGOT_PASSWORD: '/auth/forgot-password',
  RESET_PASSWORD: '/auth/reset-password',
};

/**
 * Explicit development-only mock mode flag.
 * Disabled by default; never silently activates on API failure; excluded from production builds.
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
    fullName: candidate.fullName || candidate.full_name || candidate.name || 'StyleSense Member',
    email: candidate.email,
  };
}

export function extractAuthError(error, fallbackMessage) {
  if (!error) return fallbackMessage;

  if (error.isMockError && error.message) {
    return error.message;
  }

  const status = error.response?.status;
  const serverMessage =
    error.response?.data?.message || error.response?.data?.error;

  if (status === 401) {
    return 'Invalid email or password. Please check your credentials and try again.';
  }
  if (status === 409) {
    return serverMessage || 'Unable to complete registration with the details provided.';
  }
  if (status === 429) {
    return 'Too many attempts. Please wait a moment before trying again.';
  }
  if (status && serverMessage) {
    return serverMessage;
  }
  if (error.code === 'ERR_NETWORK' || !error.response) {
    return 'Unable to reach the StyleSense authentication server. Ensure the backend API is running and try again.';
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

  const response = await apiClient.post(AUTH_ENDPOINTS.LOGIN, {
    email: email.trim().toLowerCase(),
    password,
  });
  return { user: normalizeUser(response.data), isMock: false };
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

  const response = await apiClient.post(AUTH_ENDPOINTS.REGISTER, {
    fullName: fullName.trim(),
    full_name: fullName.trim(),
    email: email.trim().toLowerCase(),
    password,
  });
  return { user: normalizeUser(response.data), isMock: false };
}

export async function logoutRequest() {
  if (isDevAuthMockEnabled()) {
    devMockUser = null;
    return { isMock: true };
  }

  await apiClient.post(AUTH_ENDPOINTS.LOGOUT);
  return { isMock: false };
}

export async function getCurrentUserRequest() {
  if (isDevAuthMockEnabled()) {
    return { user: devMockUser, isMock: true };
  }

  const response = await apiClient.get(AUTH_ENDPOINTS.PROFILE);
  return { user: normalizeUser(response.data), isMock: false };
}

export async function forgotPasswordRequest({ email }) {
  if (isDevAuthMockEnabled()) {
    return {
      message:
        'If an account exists for that email address, password reset instructions have been sent.',
      isMock: true,
    };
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
      const err = new Error('This password reset link has expired. Please request a new one.');
      err.isMockError = true;
      throw err;
    }
    if (token === 'invalid') {
      const err = new Error('This password reset link is invalid. Please request a new one.');
      err.isMockError = true;
      throw err;
    }
    return {
      message: 'Your password has been updated. You can now sign in with your new password.',
      isMock: true,
    };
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
