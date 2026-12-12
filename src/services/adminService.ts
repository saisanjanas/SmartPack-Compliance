import { apiClient, normalizeApiError } from './apiClient';
import { normalizeBackendUser, normalizeUserRole } from './authService';
import type { AccountStatus, AuditLogEntry, User, UserRole } from '../types';

function toBackendRole(role: UserRole): string {
  if (role === 'officer') return 'customs_officer';
  return role;
}

export const adminService = {
  async listUsers(): Promise<User[]> {
    try {
      const response = await apiClient.get<
        Record<string, unknown>[] | { items?: Record<string, unknown>[] }
      >('/api/v1/admin/users');
      const rows = Array.isArray(response.data)
        ? response.data
        : response.data.items || [];
      return rows.map(normalizeBackendUser);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async updateUserStatus(userId: string, status: AccountStatus): Promise<User> {
    try {
      const response = await apiClient.patch<Record<string, unknown>>(
        `/api/v1/admin/users/${userId}/status`,
        { status }
      );
      return normalizeBackendUser(response.data);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async updateUserRole(userId: string, role: UserRole): Promise<User> {
    try {
      const response = await apiClient.patch<Record<string, unknown>>(
        `/api/v1/admin/users/${userId}/role`,
        { role: toBackendRole(role) }
      );
      return normalizeBackendUser(response.data);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async listAuditLogs(): Promise<AuditLogEntry[]> {
    try {
      const response = await apiClient.get<
        Record<string, unknown>[] | { items?: Record<string, unknown>[] }
      >('/api/v1/admin/audit-logs');
      const rows = Array.isArray(response.data)
        ? response.data
        : response.data.items || [];
      return rows.map((row) => ({
        id: String(row.id || ''),
        activity: String(row.activity || ''),
        user_name: String(row.user_name || 'System'),
        user_role: normalizeUserRole(row.user_role),
        timestamp: String(row.timestamp || new Date().toISOString()),
        related_entity: String(row.related_entity || 'record'),
        entity_id: String(row.entity_id || ''),
        action_details: String(row.action_details || ''),
        source: 'live_api',
      }));
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
