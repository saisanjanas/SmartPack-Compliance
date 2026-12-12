import { apiClient, normalizeApiError, TOKEN_STORAGE_KEY } from './apiClient';
import type { AccountStatus, AuthSession, User, UserRole } from '../types';

export interface LoginPayload {
  email: string;
  password: string;
  rememberMe?: boolean;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  role: Exclude<UserRole, 'admin'>; // Self-assignment of Admin role is forbidden
  department?: string;
  store_name?: string;
}

export function normalizeUserRole(rawRole: unknown): UserRole {
  const role = String(rawRole || '').trim().toLowerCase();
  if (role === 'admin') return 'admin';
  if (role === 'customs_officer' || role === 'officer') return 'officer';
  return 'shopkeeper';
}

export function normalizeBackendUser(raw: Record<string, unknown>): User {
  const statusRaw = String(raw.status || 'active').toLowerCase();
  const status: AccountStatus =
    statusRaw === 'suspended' || statusRaw === 'pending' ? statusRaw : 'active';
  return {
    id: String(raw.id || raw.user_id || ''),
    full_name: String(raw.full_name || raw.email || 'SmartPack User'),
    email: String(raw.email || ''),
    role: normalizeUserRole(raw.role),
    status,
    department: typeof raw.department === 'string' ? raw.department : undefined,
    store_name: typeof raw.store_name === 'string' ? raw.store_name : undefined,
    registered_at: String(raw.registered_at || raw.created_at || new Date().toISOString()),
    last_login_at: typeof raw.last_login_at === 'string' ? raw.last_login_at : undefined,
  };
}

export const authService = {
  async login(payload: LoginPayload): Promise<AuthSession> {
    try {
      const response = await apiClient.post<{
        access_token: string;
        token_type?: string;
        user?: Record<string, unknown>;
      }>('/api/v1/auth/login', {
        email: payload.email,
        password: payload.password,
      });

      const { access_token, token_type = 'bearer', user: rawUser } = response.data;
      persistToken(access_token, Boolean(payload.rememberMe));

      const user = rawUser
        ? normalizeBackendUser(rawUser)
        : await authService.getCurrentUser();

      return {
        access_token,
        token_type,
        user,
        mode: 'live',
      };
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async register(payload: RegisterPayload): Promise<{ message: string; user?: User }> {
    if ((payload.role as string) === 'admin') {
      throw {
        status: 403,
        message: 'Self-assignment of Administrator role is not permitted.',
      };
    }
    try {
      const response = await apiClient.post<{
        message?: string;
        user?: Record<string, unknown>;
      }>('/api/v1/auth/register', payload);
      return {
        message: response.data.message || 'Account created successfully.',
        user: response.data.user ? normalizeBackendUser(response.data.user) : undefined,
      };
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async getCurrentUser(): Promise<User> {
    try {
      const response = await apiClient.get<Record<string, unknown>>('/api/v1/auth/me');
      return normalizeBackendUser(response.data);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async requestPasswordReset(email: string): Promise<{ message: string }> {
    try {
      const response = await apiClient.post<{ message?: string }>(
        '/api/v1/auth/forgot-password',
        { email }
      );
      return {
        message:
          response.data.message ||
          'If an account exists for that email, password reset instructions have been sent.',
      };
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  logout(): void {
    const token =
      sessionStorage.getItem(TOKEN_STORAGE_KEY) || localStorage.getItem(TOKEN_STORAGE_KEY);
    if (token) {
      void apiClient.post('/api/v1/auth/logout').catch(() => undefined);
    }
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  },
};

export function persistToken(token: string, rememberMe: boolean): void {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  if (rememberMe) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
  }
}
