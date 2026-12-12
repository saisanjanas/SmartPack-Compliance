import { apiClient, normalizeApiError } from './apiClient';
import type { ExtractedDeclarations, RegulatoryRule } from '../types';

export const complianceService = {
  /** Member 3 Regulatory Rules service */
  async listRules(): Promise<RegulatoryRule[]> {
    try {
      const response = await apiClient.get<
        RegulatoryRule[] | { items?: RegulatoryRule[] }
      >('/api/v1/compliance/rules');
      return Array.isArray(response.data) ? response.data : response.data.items || [];
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async updateRule(
    ruleId: string,
    payload: Partial<RegulatoryRule>
  ): Promise<RegulatoryRule> {
    try {
      const response = await apiClient.put<RegulatoryRule>(
        `/api/v1/compliance/rules/${encodeURIComponent(ruleId)}`,
        payload
      );
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },

  async evaluateDeclarations(declarations: ExtractedDeclarations) {
    try {
      const response = await apiClient.post('/api/v1/compliance/evaluate', {
        ocr_text: declarations.raw_ocr_text || null,
        product_data: declarations,
      });
      return response.data;
    } catch (err) {
      throw normalizeApiError(err);
    }
  },
};
