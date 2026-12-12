import { apiClient, normalizeApiError } from './apiClient';
import type { Product } from '../types';

export interface ProductCreatePayload {
  name: string;
  brand: string;
  category: string;
  manufacturer: string;
  manufacturer_address?: string;
  batch_number: string;
  quantity: number;
  unit?: string;
  net_quantity_declared?: string;
  mrp?: string;
  manufacturing_date: string;
  expiry_date: string;
  fssai_license?: string;
  veg_type?: 'veg' | 'non_veg';
  front_image_url?: string;
  back_image_url?: string;
}

export const productService = {
  async listProducts(params?: {
    search?: string;
    category?: string;
    status?: string;
  }): Promise<Product[]> {
    try {
      const response = await apiClient.get<Product[] | { items: Product[] }>(
        '/api/v1/products',
        { params }
      );
      return Array.isArray(response.data) ? response.data : response.data.items || [];
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async getProductById(productId: string): Promise<Product> {
    try {
      const response = await apiClient.get<Product>(`/api/v1/products/${productId}`);
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async createProduct(payload: ProductCreatePayload): Promise<Product> {
    try {
      const response = await apiClient.post<Product>('/api/v1/products', payload);
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async updateProduct(
    productId: string,
    payload: Partial<ProductCreatePayload>
  ): Promise<Product> {
    try {
      const response = await apiClient.put<Product>(
        `/api/v1/products/${productId}`,
        payload
      );
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async deleteProduct(productId: string): Promise<void> {
    try {
      await apiClient.delete(`/api/v1/products/${productId}`);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
