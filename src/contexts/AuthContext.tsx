import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { DEMO_ACCOUNTS } from '../mocks/demoData';
import { authService, persistToken, type RegisterPayload } from '../services/authService';
import { TOKEN_STORAGE_KEY } from '../services/apiClient';
import type { AppMode, User, UserRole } from '../types';
import { useAppMode } from './AppModeContext';

const DEMO_USER_STORAGE_KEY = 'smartpack_demo_user';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string, rememberMe?: boolean) => Promise<User>;
  loginDemoRole: (role: UserRole, rememberMe?: boolean) => User;
  register: (payload: RegisterPayload) => Promise<{ message: string }>;
  logout: () => void;
  switchModeAndLogout: (nextMode: AppMode) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { mode, setMode } = useAppMode();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function hydrateSession() {
      setLoading(true);
      if (mode === 'demo') {
        // Demo sessions live only for the current tab; clear any old persistent one.
        localStorage.removeItem(DEMO_USER_STORAGE_KEY);
        const stored = sessionStorage.getItem(DEMO_USER_STORAGE_KEY);
        if (stored) {
          try {
            const parsed = JSON.parse(stored) as User;
            if (active) setUser(parsed);
          } catch {
            if (active) setUser(null);
          }
        } else if (active) {
          setUser(null);
        }
        if (active) setLoading(false);
        return;
      }

      // Live mode: check token and fetch `/api/v1/auth/me`
      const token =
        sessionStorage.getItem(TOKEN_STORAGE_KEY) ||
        localStorage.getItem(TOKEN_STORAGE_KEY);
      if (!token) {
        if (active) {
          setUser(null);
          setLoading(false);
        }
        return;
      }

      try {
        const me = await authService.getCurrentUser();
        if (active) setUser(me);
      } catch {
        authService.logout();
        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    }

    void hydrateSession();
    return () => {
      active = false;
    };
  }, [mode]);

  const loginDemoRole = useCallback((role: UserRole, _rememberMe = false): User => {
    const match = DEMO_ACCOUNTS.find((a) => a.user.role === role) || DEMO_ACCOUNTS[0];
    const demoUser = match.user;
    localStorage.removeItem(DEMO_USER_STORAGE_KEY);
    sessionStorage.removeItem(DEMO_USER_STORAGE_KEY);
    sessionStorage.setItem(DEMO_USER_STORAGE_KEY, JSON.stringify(demoUser));
    setUser(demoUser);
    return demoUser;
  }, []);

  const login = useCallback(
    async (email: string, password: string, rememberMe = false): Promise<User> => {
      if (mode === 'demo') {
        const normalizedEmail = email.trim().toLowerCase();
        const found = DEMO_ACCOUNTS.find(
          (a) =>
            a.user.email.toLowerCase() === normalizedEmail ||
            (normalizedEmail.includes('officer') && a.user.role === 'officer') ||
            (normalizedEmail.includes('shop') && a.user.role === 'shopkeeper') ||
            (normalizedEmail.includes('admin') && a.user.role === 'admin')
        );
        if (!found) {
          throw {
            status: 401,
            message:
              'Demo credentials not recognized. Use one of the three Demo Role quick-select buttons or email officer@smartpack.demo, shopkeeper@smartpack.demo, or admin@smartpack.demo.',
          };
        }
        if (password.trim().length < 4) {
          throw {
            status: 400,
            message: 'Please enter a password (at least 4 characters in Demo Mode).',
          };
        }
        return loginDemoRole(found.user.role, rememberMe);
      }

      const session = await authService.login({ email, password, rememberMe });
      persistToken(session.access_token, rememberMe);
      setUser(session.user);
      return session.user;
    },
    [mode, loginDemoRole]
  );

  const register = useCallback(
    async (payload: RegisterPayload): Promise<{ message: string }> => {
      if (mode === 'demo') {
        return {
          message: `DEMO MODE: Registration validated for ${payload.full_name} (${payload.role}). In Demo Mode, sign in using any of the three role credentials.`,
        };
      }
      const res = await authService.register(payload);
      return { message: res.message };
    },
    [mode]
  );

  const logout = useCallback(() => {
    localStorage.removeItem(DEMO_USER_STORAGE_KEY);
    sessionStorage.removeItem(DEMO_USER_STORAGE_KEY);
    authService.logout();
    setUser(null);
  }, []);

  const switchModeAndLogout = useCallback(
    (nextMode: AppMode) => {
      logout();
      setMode(nextMode);
    },
    [logout, setMode]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        loginDemoRole,
        register,
        logout,
        switchModeAndLogout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
