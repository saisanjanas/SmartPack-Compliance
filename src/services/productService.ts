import { apiClient, normalizeApiError } from './apiClient';
import { productImageService } from './productImageService';
import type { PackageModelType, Product } from '../types';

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
  model_type?: PackageModelType;
  front_image_url?: string;
  back_image_url?: string;
}

function parseNumericMrp(rawMrp?: string): number | undefined {
  if (!rawMrp) return undefined;
  const cleaned = rawMrp.replace(/[^0-9.]/g, '');
  if (!cleaned) return undefined;
  const parsed = Number(cleaned);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : undefined;
}

function inferModelType(category?: string): PackageModelType {
  const lower = String(category || '').toLowerCase();
  if (lower.includes('beverage') || lower.includes('drink') || lower.includes('can')) {
    return 'silver_can';
  }
  if (lower.includes('oil') || lower.includes('honey') || lower.includes('jar') || lower.includes('jam')) {
    return 'amber_jar';
  }
  if (lower.includes('grain') || lower.includes('rice') || lower.includes('pouch') || lower.includes('flour')) {
    return 'rice_pouch';
  }
  return 'cookie_packet';
}

export function mapBackendProduct(
  row: Record<string, unknown>,
  images?: { front?: string; back?: string }
): Product {
  const category = String(row.category || 'Packaged Food');
  const modelType = inferModelType(category);
  const fallbackFront =
    modelType === 'silver_can'
      ? '/product-images/silver-can-front.svg'
      : modelType === 'amber_jar'
      ? '/product-images/amber-jar-front.svg'
      : modelType === 'rice_pouch'
      ? '/product-images/basmati-pouch-front.svg'
      : '/product-images/cocoa-creme-front.svg';

  return {
    id: String(row.id || ''),
    name: String(row.product_name || row.name || 'Unnamed Product'),
    brand: String(row.brand || ''),
    category,
    manufacturer: String(row.manufacturer || ''),
    batch_number: String(row.batch_number || ''),
    quantity: typeof row.quantity === 'number' ? row.quantity : 1,
    net_quantity_declared:
      typeof row.net_quantity === 'string' ? row.net_quantity : undefined,
    mrp: row.mrp != null ? `₹${row.mrp}` : undefined,
    manufacturing_date: String(row.manufacture_date || row.manufacturing_date || ''),
    expiry_date: String(row.expiry_date || ''),
    compliance_status: 'pending',
    front_image_url: images?.front || String(row.front_image_url || fallbackFront),
    back_image_url: images?.back || (typeof row.back_image_url === 'string' ? row.back_image_url : undefined),
    model_type: modelType,
    shopkeeper_id: typeof row.created_by === 'string' ? row.created_by : undefined,
    fssai_license:
      typeof row.fssai_license_no === 'string' ? row.fssai_license_no : undefined,
    created_at: String(row.created_at || new Date().toISOString()),
    updated_at: typeof row.updated_at === 'string' ? row.updated_at : undefined,
  };
}

function toBackendProductBody(payload: Partial<ProductCreatePayload>): Record<string, unknown> {
  const body: Record<string, unknown> = {};
  if (payload.name !== undefined) body.product_name = payload.name;
  if (payload.brand !== undefined) body.brand = payload.brand || null;
  if (payload.category !== undefined) body.category = payload.category || null;
  if (payload.manufacturer !== undefined) body.manufacturer = payload.manufacturer || null;
  if (payload.batch_number !== undefined) body.batch_number = payload.batch_number || null;
  if (payload.manufacturing_date !== undefined) {
    body.manufacture_date = payload.manufacturing_date || null;
  }
  if (payload.expiry_date !== undefined) {
    body.expiry_date = payload.expiry_date || null;
  }
  if (payload.net_quantity_declared !== undefined) {
    body.net_quantity = payload.net_quantity_declared || null;
  }
  if (payload.mrp !== undefined) {
    const parsed = parseNumericMrp(payload.mrp);
    if (parsed !== undefined) body.mrp = parsed;
  }
  if (payload.fssai_license !== undefined) {
    body.fssai_license_no = payload.fssai_license || null;
  }
  return body;
}

export const productService = {
  async listProducts(params?: {
    search?: string;
    category?: string;
    status?: string;
  }): Promise<Product[]> {
    try {
      const response = await apiClient.get<
        | Record<string, unknown>[]
        | { items?: Record<string, unknown>[]; products?: Record<string, unknown>[] }
      >('/api/v1/products/');
      const rawList = Array.isArray(response.data)
        ? response.data
        : response.data.products || response.data.items || [];
      let mapped = rawList.map((row) => mapBackendProduct(row));

      if (params?.search) {
        const q = params.search.toLowerCase();
        mapped = mapped.filter(
          (p) =>
            p.name.toLowerCase().includes(q) ||
            p.brand.toLowerCase().includes(q) ||
            p.batch_number.toLowerCase().includes(q)
        );
      }
      if (params?.category && params.category !== 'all') {
        mapped = mapped.filter((p) => p.category === params.category);
      }
      return mapped;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async getProductById(productId: string): Promise<Product> {
    try {
      const [prodResp, images] = await Promise.all([
        apiClient.get<Record<string, unknown>>(`/api/v1/products/${productId}`),
        productImageService.listProductImages(productId).catch(() => []),
      ]);
      const front = images.find((i) => i.image_type === 'front' && i.signed_url)?.signed_url;
      const back = images.find((i) => i.image_type === 'back' && i.signed_url)?.signed_url;
      return mapBackendProduct(prodResp.data, {
        front: front || undefined,
        back: back || undefined,
      });
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async createProduct(payload: ProductCreatePayload): Promise<Product> {
    try {
      const response = await apiClient.post<{
        product?: Record<string, unknown>;
      }>('/api/v1/products/', toBackendProductBody(payload));
      const row = response.data.product || (response.data as unknown as Record<string, unknown>);
      return mapBackendProduct(row);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async updateProduct(
    productId: string,
    payload: Partial<ProductCreatePayload>
  ): Promise<Product> {
    try {
      const response = await apiClient.patch<{
        product?: Record<string, unknown>;
      }>(`/api/v1/products/${productId}`, toBackendProductBody(payload));
      const row = response.data.product || (response.data as unknown as Record<string, unknown>);
      return mapBackendProduct(row);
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
