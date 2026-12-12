import { apiClient, normalizeApiError } from './apiClient';

export interface UploadedProductImageResponse {
  id: string;
  image_url: string;
  side: 'front' | 'back' | 'other';
  product_id?: string;
}

export interface ProductImageRecord {
  id: string;
  product_id: string;
  image_type: 'front' | 'back' | 'other';
  original_filename?: string;
  signed_url?: string | null;
}

export const productImageService = {
  async uploadProductImage(
    file: File,
    side: 'front' | 'back' | 'other',
    productId?: string
  ): Promise<UploadedProductImageResponse> {
    if (!productId) {
      throw {
        status: 400,
        message: 'A product_id is required before uploading product images.',
      };
    }
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('image_type', side);
      const response = await apiClient.post<{
        image?: Record<string, unknown>;
      }>(`/api/v1/product-images/${productId}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      const img = response.data.image || (response.data as unknown as Record<string, unknown>);
      return {
        id: String(img.id || ''),
        image_url: String(img.signed_url || ''),
        side: (img.image_type as 'front' | 'back' | 'other') || side,
        product_id: String(img.product_id || productId),
      };
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async listProductImages(productId: string): Promise<ProductImageRecord[]> {
    try {
      const response = await apiClient.get<{ images?: ProductImageRecord[] }>(
        `/api/v1/product-images/${productId}`
      );
      return response.data.images || [];
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
