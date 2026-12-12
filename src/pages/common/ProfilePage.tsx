import React from 'react';
import { useNavigate } from 'react-router-dom';
import { FlaskConical, Mail, Radio, RefreshCw, Shield, UserCheck } from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { PageHeader } from '../../components/common/Feedback';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useAppMode } from '../../contexts/AppModeContext';
import { useAuth } from '../../contexts/AuthContext';
import { formatDisplayDate, formatRoleLabel } from '../../utils/formatters';

export const ProfilePage: React.FC = () => {
  const { user, switchModeAndLogout } = useAuth();
  const { mode, demoEnabled, apiBaseUrl, backendHealth, recheckBackend } = useAppMode();
  const navigate = useNavigate();

  if (!user) return null;

  return (
    <div>
      <PageHeader
        kicker="Account & Environment"
        title="User Profile & Integration Settings"
        subtitle="Manage your session identity, role details, and Live vs Demo environment configuration."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <div className="flex items-start justify-between gap-4 border-b border-sand pb-4">
            <div className="flex items-center gap-3.5">
              <div className="flex h-12 w-12 items-center justify-center rounded-md bg-terracotta font-serif text-xl font-bold text-cream">
                {user.full_name.charAt(0)}
              </div>
              <div>
                <h2 className="font-serif text-xl font-bold text-mahogany">
                  {user.full_name}
                </h2>
                <p className="text-xs text-charcoal/75">{formatRoleLabel(user.role)}</p>
              </div>
            </div>
            <StatusBadge status={user.status} />
          </div>

          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex items-center justify-between border-b border-sand/60 pb-2">
              <dt className="flex items-center gap-2 text-charcoal/70">
                <Mail className="h-4 w-4 text-burntOrange" />
                <span>Email</span>
              </dt>
              <dd className="font-medium text-mahogany">{user.email}</dd>
            </div>
            <div className="flex items-center justify-between border-b border-sand/60 pb-2">
              <dt className="flex items-center gap-2 text-charcoal/70">
                <Shield className="h-4 w-4 text-burntOrange" />
                <span>Assigned Portal</span>
              </dt>
              <dd className="font-medium text-mahogany">{formatRoleLabel(user.role)}</dd>
            </div>
            {(user.department || user.store_name) && (
              <div className="flex items-center justify-between border-b border-sand/60 pb-2">
                <dt className="flex items-center gap-2 text-charcoal/70">
                  <UserCheck className="h-4 w-4 text-burntOrange" />
                  <span>Organization</span>
                </dt>
                <dd className="font-medium text-mahogany">
                  {user.department || user.store_name}
                </dd>
              </div>
            )}
            <div className="flex items-center justify-between">
              <dt className="text-charcoal/70">Registered On</dt>
              <dd className="font-medium text-mahogany">
                {formatDisplayDate(user.registered_at)}
              </dd>
            </div>
          </dl>
        </Card>

        <Card>
          <div className="flex items-center justify-between border-b border-sand pb-4">
            <div>
              <h2 className="font-serif text-xl font-bold text-mahogany">
                Data Mode &amp; Backend Connection
              </h2>
              <p className="text-xs text-charcoal/75">
                Demo and Live records are strictly isolated.
              </p>
            </div>
            <span className="inline-flex items-center gap-1.5 rounded border border-sand bg-vanilla px-2.5 py-1 text-xs font-semibold text-mahogany">
              {mode === 'demo' ? (
                <FlaskConical className="h-3.5 w-3.5 text-burntOrange" />
              ) : (
                <Radio className="h-3.5 w-3.5 text-burntOrange" />
              )}
              <span>{mode === 'demo' ? 'DEMO MODE' : 'LIVE MODE'}</span>
            </span>
          </div>

          <div className="mt-4 space-y-3 text-xs text-charcoal/85">
            <div className="rounded border border-sand bg-vanilla/60 p-3">
              <p className="font-semibold text-mahogany">Configured Backend URL</p>
              <code className="mt-1 block text-xs text-terracotta">{apiBaseUrl}</code>
              <p className="mt-1.5 text-[11px] text-charcoal/70">
                Target FastAPI branch: <code>feature/backend-ocr</code> (configurable via{' '}
                <code>VITE_API_BASE_URL</code>).
              </p>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-sand bg-ivory/70 p-3">
              <div>
                <p className="font-semibold text-mahogany">Live Backend Probe</p>
                <p className="text-[11px] text-charcoal/70">
                  {!backendHealth.checked
                    ? 'Not yet checked in this session.'
                    : backendHealth.reachable
                    ? `Reachable (${backendHealth.latencyMs}ms)`
                    : backendHealth.detail || 'Backend server did not respond.'}
                </p>
              </div>
              <Button
                size="sm"
                variant="secondary"
                leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
                onClick={() => void recheckBackend()}
              >
                Ping API
              </Button>
            </div>

            {demoEnabled && (<div className="pt-2">
              <Button
                variant="outline"
                onClick={() => {
                  const next = mode === 'demo' ? 'live' : 'demo';
                  switchModeAndLogout(next);
                  navigate('/login');
                }}
              >
                Switch to {mode === 'demo' ? 'Live Mode' : 'Demo Mode'} (Re-authenticate)
              </Button>
            </div>)}
          </div>
        </Card>
      </div>
    </div>
  );
};
