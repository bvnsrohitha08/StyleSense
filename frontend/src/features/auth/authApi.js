import apiClient, {
  clearAccessToken,
  getAccessToken,
  isMockApiMode,
  isRealBackendMode,
  setAccessToken,
} from '../../services/api.js';

/**
 * Environment-aligned authentication endpoints.
 * Defaults target the FastAPI backend (/api/v1/auth/*).
 */
export const AUTH_ENDPOINTS = {
  REGISTER: '/auth/register',
  LOGIN: '/auth/login',
  LOGOUT: '/auth/logout',
  PROFILE:
    import.meta.env.VITE_AUTH_PROFILE_PATH ||
    (isRealBackendMode() ? '/auth/me' : '/auth/profile'),
  FORGOT_PASSWORD: '/auth/forgot-password',
  RESET_PASSWORD: '/auth/reset-password',
};

export const PASSWORD_RECOVERY_SUPPORTED = !isRealBackendMode();

/**
 * Explicit development-only client-side mock toggle.
 * Disabled by default so requests go through apiClient to the running API server.
 */
export const isDevAuthMockEnabled = () =>
  import.meta.env.DEV && import.meta.env.VITE_ENABLE_DEV_AUTH_MOCK === 'true';

let devMockUser = null;

function normalizeUser(payload) {
  const candidate =
    payload?.user || payload?.data?.user || payload?.data || payload;
  if (!candidate || typeof candidate !== 'object' || !candidate.email) {
    return null;
  }
  return {
    id: candidate.id ?? candidate.user_id ?? null,
    fullName:
      candidate.fullName ||
      candidate.full_name ||
      candidate.name ||
      'StyleSense Member',
    email: candidate.email,
    isActive:
      typeof candidate.is_active === 'boolean' ? candidate.is_active : true,
    createdAt: candidate.created_at || null,
    updatedAt: candidate.updated_at || null,
  };
}

function extractValidationDetail(detail) {
  if (typeof detail === 'string') return detail.trim();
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

  if (error.isMockError && error.message) {
    return error.message;
  }

  if (error.code === 'UNSUPPORTED_CAPABILITY' && error.message) {
    return error.message;
  }

  const status = error.response?.status;
  const data = error.response?.data;
  const serverMessage =
    data?.message ||
    data?.error ||
    extractValidationDetail(data?.errors) ||
    extractValidationDetail(data?.detail);

  if (status === 400) {
    return serverMessage || 'Invalid request. Please check your details and try again.';
  }
  if (status === 401) {
    return (
      serverMessage ||
      'Invalid email or password. Please check your credentials and try again.'
    );
  }
  if (status === 403) {
    return serverMessage || 'Your account does not have permission to continue.';
  }
  if (status === 404) {
    return serverMessage || 'Requested authentication resource was not found.';
  }
  if (status === 409) {
    return (
      serverMessage ||
      'An account with this email address already exists.'
    );
  }
  if (status === 422 && serverMessage) {
    return serverMessage;
  }
  if (status === 429) {
    return 'Too many attempts. Please wait a moment before trying again.';
  }
  if (status >= 500) {
    return (
      serverMessage ||
      'StyleSense is experiencing a temporary server issue. Please try again shortly.'
    );
  }
  if (status && serverMessage) {
    return serverMessage;
  }
  if (error.code === 'ECONNABORTED') {
    return 'The request timed out while reaching StyleSense. Please try again.';
  }
  if (error.code === 'ERR_NETWORK' || !error.response) {
    return "We're having trouble connecting to StyleSense right now. Please try again in a moment.";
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

  clearAccessToken();

  const response = await apiClient.post(AUTH_ENDPOINTS.LOGIN, {
    email: email.trim().toLowerCase(),
    password,
  });

  const accessToken = response.data?.access_token;
  if (typeof accessToken === 'string' && accessToken.trim()) {
    setAccessToken(accessToken, response.data?.expires_in);
    try {
      const profileResponse = await apiClient.get(AUTH_ENDPOINTS.PROFILE);
      const user = normalizeUser(profileResponse.data);
      if (!user) {
        clearAccessToken();
        throw new Error(
          'Sign in succeeded, but your user profile could not be loaded.'
        );
      }
      return { user, isMock: false };
    } catch (profileError) {
      clearAccessToken();
      throw profileError;
    }
  }

  // Cookie-based mock API fallback shape when explicitly configured via VITE_API_BASE_URL
  if (!isRealBackendMode()) {
    return { user: normalizeUser(response.data), isMock: false };
  }

  throw new Error(
    'Sign in succeeded, but no valid session token was returned by the server.'
  );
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

  const normalizedName = fullName.trim();
  const normalizedEmail = email.trim().toLowerCase();

  if (isRealBackendMode()) {
    await apiClient.post(AUTH_ENDPOINTS.REGISTER, {
      name: normalizedName,
      email: normalizedEmail,
      password,
    });
    // Real backend registration returns UserProfileResponse without JWT; perform a genuine login.
    return loginRequest({ email: normalizedEmail, password });
  }

  const response = await apiClient.post(AUTH_ENDPOINTS.REGISTER, {
    fullName: normalizedName,
    full_name: normalizedName,
    email: normalizedEmail,
    password,
  });
  return { user: normalizeUser(response.data), isMock: false };
}

export async function logoutRequest() {
  if (isDevAuthMockEnabled()) {
    devMockUser = null;
    clearAccessToken();
    return { isMock: true };
  }

  try {
    if (!isRealBackendMode() || getAccessToken()) {
      await apiClient.post(AUTH_ENDPOINTS.LOGOUT);
    }
  } finally {
    clearAccessToken();
  }
  return { isMock: false };
}

export async function getCurrentUserRequest() {
  if (isDevAuthMockEnabled()) {
    return { user: devMockUser, isMock: true };
  }

  if (isRealBackendMode() && !getAccessToken()) {
    return { user: null, isMock: false };
  }

  try {
    const response = await apiClient.get(AUTH_ENDPOINTS.PROFILE);
    return { user: normalizeUser(response.data), isMock: false };
  } catch (error) {
    const status = error?.response?.status;
    if (status === 401 || status === 403) {
      clearAccessToken();
      return { user: null, isMock: false };
    }
    throw error;
  }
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

  if (!PASSWORD_RECOVERY_SUPPORTED) {
    const err = new Error(
      'Password recovery is not available on this server yet.'
    );
    err.code = 'UNSUPPORTED_CAPABILITY';
    throw err;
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
    return {
      message:
        'Your password has been updated. You can now sign in with your new password.',
      isMock: true,
    };
  }

  if (!PASSWORD_RECOVERY_SUPPORTED) {
    const err = new Error(
      'Password recovery is not available on this server yet.'
    );
    err.code = 'UNSUPPORTED_CAPABILITY';
    throw err;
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
