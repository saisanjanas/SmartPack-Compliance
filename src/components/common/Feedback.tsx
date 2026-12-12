import React, { createContext, useCallback, useContext, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  FlaskConical,
  Info,
  Radio,
  X,
  XCircle,
} from 'lucide-react';
import { useAppMode } from '../../contexts/AppModeContext';

export const Skeleton: React.FC<{ className?: string }> = ({ className = '' }) => (
  <div
    className={`animate-pulse rounded bg-sand/60 ${className}`}
    aria-hidden="true"
  />
);

export const EmptyState: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="flex flex-col items-center justify-center rounded-md border border-dashed border-mutedBeige bg-cream/70 px-6 py-12 text-center">
    <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-md border border-sand bg-vanilla text-terracotta">
      {icon}
    </div>
    <h3 className="font-serif text-lg font-semibold text-mahogany">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-charcoal/75">{description}</p>
    {action && <div className="mt-5">{action}</div>}
  </div>
);

export const PageHeader: React.FC<{
  kicker?: string;
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}> = ({ title, actions }) => (
  <div className="mb-10 flex flex-col items-center gap-5 border-b border-sand pb-6 text-center">
    <h1 className="whitespace-nowrap font-serif font-bold tracking-tight text-mahogany text-[clamp(1.5rem,4vw,2.25rem)]">
      {title}
    </h1>
    {actions && <div className="flex flex-wrap items-center justify-center gap-3">{actions}</div>}
  </div>
);

export const DemoModeBanner: React.FC = () => {
  const { mode, apiBaseUrl, backendHealth } = useAppMode();

  if (mode === 'demo') {
    return (
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-amberGold/50 bg-status-warningBg px-4 py-1.5 text-xs text-mahogany">
        <div className="flex items-center gap-2">
          <FlaskConical className="h-3.5 w-3.5 text-burntOrange shrink-0" />
          <strong className="font-semibold">DEMO MODE</strong>
        </div>
        <span />
      </div>
    );
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand bg-vanilla/80 px-4 py-1.5 text-xs text-mahogany">
      <div className="flex items-center gap-2">
        <Radio
          className={`h-3.5 w-3.5 shrink-0 ${
            backendHealth.reachable ? 'text-status-compliant' : 'text-status-violation'
          }`}
        />
        <span>
          <strong className="font-semibold">LIVE MODE:</strong> Connected target{' '}
          <code className="rounded bg-cream px-1.5 py-0.5 text-[11px]">
            {apiBaseUrl}
          </code>
        </span>
      </div>
      <span
        className={`text-[11px] font-medium ${
          backendHealth.reachable ? 'text-status-compliant' : 'text-status-violation'
        }`}
      >
        {!backendHealth.checked
          ? 'Checking backend...'
          : backendHealth.reachable
          ? `Backend reachable (${backendHealth.latencyMs}ms)`
          : 'Backend unreachable — verify FastAPI server'}
      </span>
    </div>
  );
};

/* Toast Notifications */
type ToastTone = 'success' | 'error' | 'warning' | 'info';

interface ToastItem {
  id: string;
  title: string;
  message?: string;
  tone: ToastTone;
}

interface ToastContextValue {
  pushToast: (title: string, message?: string, tone?: ToastTone) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const pushToast = useCallback(
    (title: string, message?: string, tone: ToastTone = 'info') => {
      const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      setToasts((prev) => [...prev, { id, title, message, tone }]);
      window.setTimeout(() => {
        setToasts((prev) => prev.filter((t) => t.id !== id));
      }, 4500);
    },
    []
  );

  const dismiss = (id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  return (
    <ToastContext.Provider value={{ pushToast }}>
      {children}
      <div
        className="fixed bottom-4 right-4 z-[60] flex w-full max-w-sm flex-col gap-2 px-4 sm:px-0"
        aria-live="polite"
      >
        {toasts.map((t) => {
          const icon = {
            success: <CheckCircle2 className="h-4 w-4 text-status-compliant shrink-0" />,
            error: <XCircle className="h-4 w-4 text-status-violation shrink-0" />,
            warning: <AlertTriangle className="h-4 w-4 text-status-warning shrink-0" />,
            info: <Info className="h-4 w-4 text-burntOrange shrink-0" />,
          }[t.tone];

          return (
            <div
              key={t.id}
              className="flex items-start gap-3 rounded-md border border-sand bg-cream p-3.5 shadow-elevated"
            >
              {icon}
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold text-mahogany">{t.title}</p>
                {t.message && (
                  <p className="mt-0.5 text-xs text-charcoal/80">{t.message}</p>
                )}
              </div>
              <button
                type="button"
                onClick={() => dismiss(t.id)}
                aria-label="Dismiss notification"
                className="rounded p-1 text-mahogany/60 hover:bg-vanilla hover:text-mahogany"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
};

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error('useToast must be used within ToastProvider');
  }
  return ctx;
}
