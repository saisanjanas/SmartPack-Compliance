import { apiClient, normalizeApiError, TOKEN_STORAGE_KEY } from './apiClient';
import type { AuthSession, User, UserRole } from '../types';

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

export const authService = {
  async login(payload: LoginPayload): Promise<AuthSession> {
    try {
      // Supports standard FastAPI JSON login or OAuth2 form endpoints
      const response = await apiClient.post<{
        access_token: string;
        token_type?: string;
        user: User;
      }>('/api/v1/auth/login', {
        email: payload.email,
        password: payload.password,
      });

      const { access_token, token_type = 'bearer', user } = response.data;
      persistToken(access_token, Boolean(payload.rememberMe));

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
      const response = await apiClient.post<{ message?: string; user?: User }>(
        '/api/v1/auth/register',
        payload
      );
      return {
        message: response.data.message || 'Account created successfully.',
        user: response.data.user,
      };
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async getCurrentUser(): Promise<User> {
    try {
      const response = await apiClient.get<User>('/api/v1/auth/me');
      return response.data;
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
