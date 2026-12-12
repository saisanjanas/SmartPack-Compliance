import { apiClient, normalizeApiError } from './apiClient';
import type {
  CheckOutcome,
  ComplianceCheckItem,
  ComplianceStatus,
  ExtractedDeclarations,
  InspectionRecord,
  PackageModelType,
} from '../types';

export interface RunInspectionPayload {
  frontImage: File;
  backImage?: File | null;
  productId?: string;
  productNameHint?: string;
}

function readExtractedField(raw: unknown): string | null {
  if (raw == null) return null;
  if (typeof raw === 'string') return raw.trim() || null;
  if (typeof raw === 'object' && 'value' in (raw as Record<string, unknown>)) {
    const val = (raw as { value?: unknown }).value;
    return val != null && String(val).trim() ? String(val).trim() : null;
  }
  return null;
}

function mapComplianceStatus(rawCompliance: unknown, rawPipelineStatus: unknown): ComplianceStatus {
  const c = String(rawCompliance || '').toLowerCase();
  const s = String(rawPipelineStatus || '').toLowerCase();
  if (c === 'compliant') return 'compliant';
  if (c === 'non_compliant') return 'non_compliant';
  if (c === 'needs_review' || c === 'review_required') return 'review_required';
  if (s === 'pending' || s === 'processing') return 'pending';
  return 'review_required';
}

function mapCheckStatus(raw: unknown): CheckOutcome {
  const s = String(raw || '').toLowerCase();
  if (s === 'pass' || s === 'passed') return 'passed';
  if (s === 'fail' || s === 'failed') return 'failed';
  if (s === 'warning') return 'warning';
  if (s === 'not_found' || s === 'missing') return 'missing';
  return 'ocr_unreadable';
}

function inferModelType(category?: string): PackageModelType {
  const lower = String(category || '').toLowerCase();
  if (lower.includes('beverage') || lower.includes('can')) return 'silver_can';
  if (lower.includes('oil') || lower.includes('honey') || lower.includes('jar')) return 'amber_jar';
  if (lower.includes('grain') || lower.includes('rice') || lower.includes('pouch')) return 'rice_pouch';
  return 'cookie_packet';
}

export function mapBackendInspection(raw: Record<string, unknown>): InspectionRecord {
  const product = (raw.product as Record<string, unknown> | null) || {};
  const edRaw = (raw.extracted_data as Record<string, unknown> | null) || {};
  const rawResults = Array.isArray(raw.results) ? raw.results : [];
  const category = String(product.category || raw.category || 'Packaged Food');
  const modelType = inferModelType(category);
  const defaultFront =
    modelType === 'silver_can'
      ? '/product-images/silver-can-front.svg'
      : modelType === 'amber_jar'
      ? '/product-images/amber-jar-front.svg'
      : modelType === 'rice_pouch'
      ? '/product-images/basmati-pouch-front.svg'
      : '/product-images/cocoa-creme-front.svg';

  const extractedData: ExtractedDeclarations = {
    product_name:
      readExtractedField(edRaw.generic_product_name) ||
      readExtractedField(edRaw.product_name),
    brand: readExtractedField(edRaw.brand_name) || readExtractedField(edRaw.brand),
    manufacturer: readExtractedField(edRaw.manufacturer_or_marketer) || readExtractedField(edRaw.manufacturer),
    net_quantity: readExtractedField(edRaw.net_weight) || readExtractedField(edRaw.net_quantity),
    mrp: readExtractedField(edRaw.mrp),
    batch_number: readExtractedField(edRaw.batch_or_lot_number) || readExtractedField(edRaw.batch_number),
    manufacturing_date: readExtractedField(edRaw.manufacturing_date) || readExtractedField(edRaw.packing_date),
    expiry_date: readExtractedField(edRaw.expiry_or_use_by_date) || readExtractedField(edRaw.expiry_date),
    ingredients: readExtractedField(edRaw.ingredients),
    country_of_origin: readExtractedField(edRaw.country_of_origin),
    customer_care: readExtractedField(edRaw.consumer_care_details),
    raw_ocr_text: typeof raw.raw_ocr_text === 'string' ? raw.raw_ocr_text : undefined,
    ocr_confidence:
      typeof raw.ocr_confidence === 'number'
        ? Math.round(raw.ocr_confidence * 100)
        : undefined,
  };

  const checks: ComplianceCheckItem[] = rawResults.map((row, idx) => {
    const r = row as Record<string, unknown>;
    const field = String(r.field_checked || r.field || `check_${idx + 1}`);
    return {
      id: String(r.id || `chk-${idx + 1}`),
      field,
      title: field.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
      status: mapCheckStatus(r.result),
      extracted_value: r.extracted_value != null ? String(r.extracted_value) : null,
      expected_requirement: String(r.expected_value || 'Regulatory label declaration requirement'),
      regulatory_reference: typeof r.evidence === 'string' ? r.evidence : undefined,
      explanation: typeof r.explanation === 'string' ? r.explanation : undefined,
      evidence_snippet: typeof r.evidence === 'string' ? r.evidence : undefined,
    };
  });

  const warnings = Array.isArray(raw.ocr_warnings)
    ? raw.ocr_warnings.map((w) => String(w))
    : undefined;

  return {
    id: String(raw.id || ''),
    product_id: raw.product_id ? String(raw.product_id) : undefined,
    product_name: String(
      product.product_name ||
        extractedData.product_name ||
        raw.product_name ||
        'Submitted Package'
    ),
    brand: typeof product.brand === 'string' ? product.brand : extractedData.brand || undefined,
    category,
    batch_number:
      typeof product.batch_number === 'string'
        ? product.batch_number
        : extractedData.batch_number || undefined,
    officer_id: String(raw.inspected_by || ''),
    officer_name: raw.inspected_by ? `Officer (${String(raw.inspected_by).slice(0, 8)})` : 'Pending Assignment',
    inspected_at: String(raw.completed_at || raw.created_at || new Date().toISOString()),
    status: mapComplianceStatus(raw.compliance_status, raw.status),
    compliance_score:
      typeof raw.ocr_confidence === 'number'
        ? Math.round(raw.ocr_confidence * 100)
        : null,
    front_image_url:
      typeof raw.front_image_url === 'string' && raw.front_image_url
        ? raw.front_image_url
        : defaultFront,
    back_image_url:
      typeof raw.back_image_url === 'string' && raw.back_image_url
        ? raw.back_image_url
        : undefined,
    model_type: modelType,
    extracted_data: extractedData,
    checks,
    ocr_warnings: warnings,
    ai_summary: typeof raw.ai_summary === 'string' ? raw.ai_summary : null,
    source: 'live_api',
  };
}

export const inspectionService = {
  async listInspections(params?: {
    status?: string;
    search?: string;
  }): Promise<InspectionRecord[]> {
    try {
      const response = await apiClient.get<
        | Record<string, unknown>[]
        | { items?: Record<string, unknown>[]; inspections?: Record<string, unknown>[] }
      >('/api/v1/inspections/');
      const rawList = Array.isArray(response.data)
        ? response.data
        : response.data.inspections || response.data.items || [];
      let mapped = rawList.map(mapBackendInspection);

      if (params?.status && params.status !== 'all') {
        mapped = mapped.filter((i) => i.status === params.status);
      }
      if (params?.search) {
        const q = params.search.toLowerCase();
        mapped = mapped.filter(
          (i) =>
            i.id.toLowerCase().includes(q) ||
            i.product_name.toLowerCase().includes(q) ||
            (i.brand || '').toLowerCase().includes(q)
        );
      }
      return mapped;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async getInspectionById(inspectionId: string): Promise<InspectionRecord> {
    try {
      const response = await apiClient.get<Record<string, unknown>>(
        `/api/v1/inspections/${inspectionId}`
      );
      return mapBackendInspection(response.data);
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

      const response = await apiClient.post<Record<string, unknown>>(
        '/api/v1/inspections/analyze',
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          timeout: 120000,
        }
      );
      return mapBackendInspection(response.data);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async requestShopkeeperInspection(productId: string): Promise<InspectionRecord> {
    try {
      const response = await apiClient.post<Record<string, unknown>>(
        '/api/v1/inspections/request',
        { product_id: productId }
      );
      return mapBackendInspection(response.data);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async runComplianceCheck(inspectionId: string): Promise<void> {
    try {
      await apiClient.post(`/api/v1/inspections/${inspectionId}/run-compliance`);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async downloadLiveReportPdf(inspectionId: string): Promise<void> {
    try {
      const response = await apiClient.get<Blob>(
        `/api/v1/inspections/${inspectionId}/report`,
        { responseType: 'blob' }
      );
      const url = URL.createObjectURL(response.data);
      const link = document.createElement('a');
      link.href = url;
      link.download = `inspection-${inspectionId}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
