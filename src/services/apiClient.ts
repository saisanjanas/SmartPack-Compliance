import axios, { AxiosError, AxiosInstance } from 'axios';
import type { ApiServiceError } from '../types';

const DEFAULT_BASE_URL = 'http://localhost:8000';
const DEFAULT_TIMEOUT = 25000;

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

export function normalizeApiError(err: unknown): ApiServiceError {
  if (axios.isAxiosError(err)) {
    const axiosErr = err as AxiosError<{ detail?: string; message?: string }>;
    if (!axiosErr.response) {
      return {
        message: 'Unable to reach the SmartPack backend server.',
        detail: `No response from ${API_BASE_URL}. Verify the FastAPI server (branch feature/backend-ocr) is running or switch to Demo Mode.`,
        isNetworkError: true,
      };
    }
    const status = axiosErr.response.status;
    const serverDetail =
      axiosErr.response.data?.detail || axiosErr.response.data?.message;
    return {
      status,
      message: serverDetail || `Backend request failed (${status}).`,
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
    // Some FastAPI apps expose root `/` or `/docs` without `/health`
    try {
      await apiClient.get('/docs', { timeout: 4000 });
      return { reachable: true, latencyMs: Math.round(performance.now() - started) };
    } catch {
      const normalized = normalizeApiError(err);
      return { reachable: false, detail: normalized.detail || normalized.message };
    }
  }
}
