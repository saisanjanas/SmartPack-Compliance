import { apiClient, normalizeApiError } from './apiClient';

export interface UploadedProductImageResponse {
  id: string;
  image_url: string;
  side: 'front' | 'back';
  product_id?: string;
}

export const productImageService = {
  async uploadProductImage(
    file: File,
    side: 'front' | 'back',
    productId?: string
  ): Promise<UploadedProductImageResponse> {
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('side', side);
      if (productId) {
        formData.append('product_id', productId);
      }
      const response = await apiClient.post<UploadedProductImageResponse>(
        '/api/v1/product-images/upload',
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
};
