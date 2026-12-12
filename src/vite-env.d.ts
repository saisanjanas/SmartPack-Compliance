/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
  readonly VITE_DEFAULT_MODE?: 'demo' | 'live';
  readonly VITE_API_TIMEOUT_MS?: string;
  readonly VITE_ENABLE_DEMO?: 'true' | 'false';
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
