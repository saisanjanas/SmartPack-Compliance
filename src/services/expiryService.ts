import { apiClient, normalizeApiError } from './apiClient';
import type { ExpiryRecord } from '../types';

export const expiryService = {
  /** Member 3 Expiry Monitoring service */
  async getExpiryInventory(): Promise<ExpiryRecord[]> {
    try {
      const response = await apiClient.get<
        ExpiryRecord[] | { items: ExpiryRecord[] }
      >('/api/v1/expiry/products');
      return Array.isArray(response.data) ? response.data : response.data.items || [];
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
