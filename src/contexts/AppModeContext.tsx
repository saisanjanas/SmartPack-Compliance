import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { API_BASE_URL, checkBackendHealth } from '../services/apiClient';
import type { AppMode } from '../types';

const MODE_STORAGE_KEY = 'smartpack_app_mode';
const DEMO_ENABLED = import.meta.env.VITE_ENABLE_DEMO !== 'false';

interface AppModeContextValue {
  mode: AppMode;
  /** false = demo mode is fully disabled (integration / production build) */
  demoEnabled: boolean;
  setMode: (next: AppMode) => void;
  apiBaseUrl: string;
  backendHealth: {
    checked: boolean;
    reachable: boolean;
    latencyMs?: number;
    detail?: string;
  };
  recheckBackend: () => Promise<void>;
}

const AppModeContext = createContext<AppModeContextValue | null>(null);

export const AppModeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mode, setModeState] = useState<AppMode>(() => {
    if (!DEMO_ENABLED) return 'live';
    const saved = localStorage.getItem(MODE_STORAGE_KEY);
    if (saved === 'live' || saved === 'demo') return saved;
    const envDefault = import.meta.env.VITE_DEFAULT_MODE;
    return envDefault === 'live' ? 'live' : 'demo';
  });

  const [backendHealth, setBackendHealth] = useState<AppModeContextValue['backendHealth']>({
    checked: false,
    reachable: false,
  });

  const recheckBackend = useCallback(async () => {
    const res = await checkBackendHealth();
    setBackendHealth({ checked: true, ...res });
  }, []);

  useEffect(() => {
    if (mode === 'live') {
      void recheckBackend();
    }
  }, [mode, recheckBackend]);

  const setMode = useCallback((requested: AppMode) => {
    const next: AppMode = DEMO_ENABLED ? requested : 'live';
    localStorage.setItem(MODE_STORAGE_KEY, next);
    setModeState(next);
  }, []);

  return (
    <AppModeContext.Provider
      value={{
        mode,
        demoEnabled: DEMO_ENABLED,
        setMode,
        apiBaseUrl: API_BASE_URL,
        backendHealth,
        recheckBackend,
      }}
    >
      {children}
    </AppModeContext.Provider>
  );
};

export function useAppMode(): AppModeContextValue {
  const ctx = useContext(AppModeContext);
  if (!ctx) {
    throw new Error('useAppMode must be used inside AppModeProvider');
  }
  return ctx;
}
