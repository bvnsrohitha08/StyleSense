import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from 'react';
import { AuthContext } from './authContextObject.js';
import {
  extractAuthError,
  getCurrentUserRequest,
  isDevAuthMockEnabled,
  loginRequest,
  logoutRequest,
  registerRequest,
} from '../features/auth/authApi.js';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isInitializing, setIsInitializing] = useState(true);
  const [authError, setAuthError] = useState('');
  const [isMockSession, setIsMockSession] = useState(false);

  const restoreSession = useCallback(async () => {
    setIsInitializing(true);
    try {
      const result = await getCurrentUserRequest();
      setUser(result.user || null);
      setIsMockSession(Boolean(result.isMock && result.user));
    } catch {
      // Unauthenticated or backend unavailable on initial check
      setUser(null);
      setIsMockSession(false);
    } finally {
      setIsInitializing(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const result = await getCurrentUserRequest();
        if (active) {
          setUser(result.user || null);
          setIsMockSession(Boolean(result.isMock && result.user));
        }
      } catch {
        if (active) {
          setUser(null);
          setIsMockSession(false);
        }
      } finally {
        if (active) {
          setIsInitializing(false);
        }
      }
    })();

    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async ({ email, password }) => {
    setAuthError('');
    try {
      const result = await loginRequest({ email, password });
      if (!result.user) {
        const message =
          'Sign in succeeded, but no user profile was returned by the server.';
        setAuthError(message);
        throw new Error(message);
      }
      setUser(result.user);
      setIsMockSession(Boolean(result.isMock));
      return result.user;
    } catch (error) {
      const message = extractAuthError(
        error,
        'Unable to sign in right now. Please try again.'
      );
      setAuthError(message);
      throw new Error(message, { cause: error });
    }
  }, []);

  const register = useCallback(async ({ fullName, email, password }) => {
    setAuthError('');
    try {
      const result = await registerRequest({ fullName, email, password });
      if (!result.user) {
        const message =
          'Account creation succeeded, but no user profile was returned by the server.';
        setAuthError(message);
        throw new Error(message);
      }
      setUser(result.user);
      setIsMockSession(Boolean(result.isMock));
      return result.user;
    } catch (error) {
      const message = extractAuthError(
        error,
        'Unable to create your account right now. Please try again.'
      );
      setAuthError(message);
      throw new Error(message, { cause: error });
    }
  }, []);

  const logout = useCallback(async () => {
    setAuthError('');
    try {
      await logoutRequest();
    } catch {
      // Clear local session state even if network call fails
    } finally {
      setUser(null);
      setIsMockSession(false);
    }
  }, []);

  const clearAuthError = useCallback(() => {
    setAuthError('');
  }, []);

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      isInitializing,
      authError,
      isMockMode: isDevAuthMockEnabled(),
      isMockSession,
      login,
      register,
      logout,
      restoreSession,
      clearAuthError,
    }),
    [
      user,
      isInitializing,
      authError,
      isMockSession,
      login,
      register,
      logout,
      restoreSession,
      clearAuthError,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
