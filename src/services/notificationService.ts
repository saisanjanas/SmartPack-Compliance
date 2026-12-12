import { apiClient, normalizeApiError } from './apiClient';
import type { NotificationItem } from '../types';

export const notificationService = {
  async listNotifications(): Promise<NotificationItem[]> {
    try {
      const response = await apiClient.get<
        NotificationItem[] | { items: NotificationItem[] }
      >('/api/v1/notifications');
      return Array.isArray(response.data) ? response.data : response.data.items || [];
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async markAsRead(notificationId: string): Promise<void> {
    try {
      await apiClient.patch(`/api/v1/notifications/${notificationId}/read`);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async markAllRead(): Promise<void> {
    try {
      await apiClient.patch('/api/v1/notifications/read-all');
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
