import { apiClient, normalizeApiError } from './apiClient';
import type { InspectionRecord } from '../types';

export interface RunInspectionPayload {
  frontImage: File;
  backImage?: File | null;
  productId?: string;
  productNameHint?: string;
}

export const inspectionService = {
  async listInspections(params?: {
    status?: string;
    search?: string;
  }): Promise<InspectionRecord[]> {
    try {
      const response = await apiClient.get<
        InspectionRecord[] | { items: InspectionRecord[] }
      >('/api/v1/inspections', { params });
      return Array.isArray(response.data) ? response.data : response.data.items || [];
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async getInspectionById(inspectionId: string): Promise<InspectionRecord> {
    try {
      const response = await apiClient.get<InspectionRecord>(
        `/api/v1/inspections/${inspectionId}`
      );
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async analyzeProductLabel(payload: RunInspectionPayload): Promise<InspectionRecord> {
    try {
      const formData = new FormData();
      formData.append('front_image', payload.frontImage);
      if (payload.backImage) {
        formData.append('back_image', payload.backImage);
      }
      if (payload.productId) {
        formData.append('product_id', payload.productId);
      }
      if (payload.productNameHint) {
        formData.append('product_name', payload.productNameHint);
      }

      const response = await apiClient.post<InspectionRecord>(
        '/api/v1/inspections/analyze',
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
        }
      );
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async requestShopkeeperInspection(productId: string): Promise<InspectionRecord> {
    try {
      const response = await apiClient.post<InspectionRecord>(
        '/api/v1/inspections/request',
        { product_id: productId }
      );
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
