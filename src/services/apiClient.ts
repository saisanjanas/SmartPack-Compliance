import axios, { AxiosError, AxiosInstance } from 'axios';
import type { ApiServiceError } from '../types';

const DEFAULT_BASE_URL = 'http://localhost:8000';
const DEFAULT_TIMEOUT = 60000;

export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, '') ||
  DEFAULT_BASE_URL;

const TIMEOUT_MS = Number(import.meta.env.VITE_API_TIMEOUT_MS) || DEFAULT_TIMEOUT;

export const TOKEN_STORAGE_KEY = 'smartpack_auth_token';

export const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: TIMEOUT_MS,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token =
    sessionStorage.getItem(TOKEN_STORAGE_KEY) || localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

function formatFastApiDetail(rawDetail: unknown): string | undefined {
  if (typeof rawDetail === 'string' && rawDetail.trim()) {
    return rawDetail.trim();
  }
  if (Array.isArray(rawDetail)) {
    const parts = rawDetail
      .map((item) => {
        if (typeof item === 'string') return item;
        if (item && typeof item === 'object') {
          const rec = item as { loc?: unknown[]; msg?: string };
          const loc = Array.isArray(rec.loc)
            ? rec.loc.filter((seg) => seg !== 'body').join('.')
            : '';
          return loc ? `${loc}: ${rec.msg || 'Invalid value'}` : rec.msg || '';
        }
        return '';
      })
      .filter(Boolean);
    if (parts.length > 0) return parts.join('; ');
  }
  return undefined;
}

export function normalizeApiError(err: unknown): ApiServiceError {
  if (axios.isAxiosError(err)) {
    const axiosErr = err as AxiosError<{ detail?: unknown; message?: string }>;
    if (axiosErr.code === 'ECONNABORTED') {
      return {
        message: 'The backend request timed out.',
        detail: 'Synchronous OCR or compliance processing took longer than expected. Please retry.',
        isNetworkError: true,
      };
    }
    if (!axiosErr.response) {
      return {
        message: 'Unable to reach the SmartPack backend server.',
        detail: `No response from ${API_BASE_URL}. Verify the FastAPI server is running or switch to Demo Mode.`,
        isNetworkError: true,
      };
    }
    const status = axiosErr.response.status;
    const serverDetail =
      formatFastApiDetail(axiosErr.response.data?.detail) ||
      (typeof axiosErr.response.data?.message === 'string'
        ? axiosErr.response.data.message
        : undefined);

    let fallbackMsg = `Backend request failed (${status}).`;
    if (status === 401) fallbackMsg = 'Your session has expired or is unauthorized. Please sign in again.';
    else if (status === 403) fallbackMsg = 'You do not have permission to perform this action.';
    else if (status === 404) fallbackMsg = 'Requested record was not found.';
    else if (status === 422) fallbackMsg = 'Submitted data failed validation.';
    else if (status === 429) fallbackMsg = 'Too many requests. Please wait and try again.';
    else if (status >= 500) fallbackMsg = 'A backend server error occurred.';

    return {
      status,
      message: serverDetail || fallbackMsg,
      detail: serverDetail,
      isNetworkError: false,
    };
  }
  if (err instanceof Error) {
    return { message: err.message };
  }
  return { message: 'An unexpected error occurred.' };
}

export async function checkBackendHealth(): Promise<{
  reachable: boolean;
  latencyMs?: number;
  detail?: string;
}> {
  const started = performance.now();
  try {
    await apiClient.get('/health', { timeout: 4000 });
    return { reachable: true, latencyMs: Math.round(performance.now() - started) };
  } catch (err) {
    try {
      await apiClient.get('/docs', { timeout: 4000 });
      return { reachable: true, latencyMs: Math.round(performance.now() - started) };
    } catch {
      const normalized = normalizeApiError(err);
      return { reachable: false, detail: normalized.detail || normalized.message };
    }
  }
}
