import { apiClient, normalizeApiError } from './apiClient';
import type { AccountStatus, AuditLogEntry, User, UserRole } from '../types';

export const adminService = {
  async listUsers(): Promise<User[]> {
    try {
      const response = await apiClient.get<User[] | { items: User[] }>(
        '/api/v1/admin/users'
      );
      return Array.isArray(response.data) ? response.data : response.data.items || [];
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async updateUserStatus(userId: string, status: AccountStatus): Promise<User> {
    try {
      const response = await apiClient.patch<User>(
        `/api/v1/admin/users/${userId}/status`,
        { status }
      );
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async updateUserRole(userId: string, role: UserRole): Promise<User> {
    try {
      const response = await apiClient.patch<User>(
        `/api/v1/admin/users/${userId}/role`,
        { role }
      );
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async listAuditLogs(): Promise<AuditLogEntry[]> {
    try {
      const response = await apiClient.get<
        AuditLogEntry[] | { items: AuditLogEntry[] }
      >('/api/v1/admin/audit-logs');
      return Array.isArray(response.data) ? response.data : response.data.items || [];
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
