import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Eye,
  EyeOff,
  FlaskConical,
  Lock,
  Radio,
  ShieldCheck,
  Store,
  UserCog,
} from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Input } from '../../components/common/FormControls';
import { Modal } from '../../components/common/Modal';
import { useToast } from '../../components/common/Feedback';
import { useAppMode } from '../../contexts/AppModeContext';
import { useAuth } from '../../contexts/AuthContext';
import { DEMO_ACCOUNTS } from '../../mocks/demoData';
import { authService } from '../../services/authService';
import type { UserRole } from '../../types';

interface LoginPageProps {
  onReplayIntro?: () => void;
}

export const LoginPage: React.FC<LoginPageProps> = () => {
  const { mode, demoEnabled, setMode, apiBaseUrl, backendHealth, recheckBackend } = useAppMode();
  const { login, loginDemoRole } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState(demoEnabled ? 'officer@smartpack.demo' : '');
  const [password, setPassword] = useState(demoEnabled ? 'demo-officer' : '');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [forgotOpen, setForgotOpen] = useState(false);
  const [forgotEmail, setForgotEmail] = useState('');
  const [forgotLoading, setForgotLoading] = useState(false);

  const routeForRole = (role: UserRole) => {
    if (role === 'officer') return '/officer/dashboard';
    if (role === 'shopkeeper') return '/shopkeeper/dashboard';
    return '/admin/dashboard';
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    if (!email.trim() || !password) {
      setErrorMsg('Please enter both your email address and password.');
      return;
    }

    setSubmitting(true);
    try {
      const signedIn = await login(email, password, rememberMe);
      pushToast(
        'Signed In',
        `Welcome back, ${signedIn.full_name}.`,
        'success'
      );
      navigate(routeForRole(signedIn.role), { replace: true });
    } catch (err: unknown) {
      const msg =
        (err as { message?: string })?.message ||
        'Authentication failed. Please check your credentials.';
      setErrorMsg(msg);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoQuickSignIn = (role: UserRole) => {
    if (mode !== 'demo') {
      setMode('demo');
    }
    const demoUser = loginDemoRole(role, rememberMe);
    pushToast(
      'Demo Session Started',
      `Entered ${demoUser.role.toUpperCase()} portal as ${demoUser.full_name} (DEMO MODE).`,
      'info'
    );
    navigate(routeForRole(demoUser.role), { replace: true });
  };

  const handleForgotSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!forgotEmail.trim()) return;
    setForgotLoading(true);
    try {
      if (mode === 'demo') {
        pushToast(
          'Demo Password Reset',
          'In Demo Mode, use the quick-select role buttons or demo passwords shown on the card.',
          'info'
        );
        setForgotOpen(false);
      } else {
        const res = await authService.requestPasswordReset(forgotEmail.trim());
        pushToast('Reset Request Sent', res.message, 'success');
        setForgotOpen(false);
      }
    } catch (err: unknown) {
      pushToast(
        'Reset Request Failed',
        (err as { message?: string })?.message || 'Unable to reach auth endpoint.',
        'error'
      );
    } finally {
      setForgotLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen flex flex-col justify-center overflow-hidden bg-ivory px-4 py-10 sm:px-6">
      {/* Realistic Studio Product Photography Background with Soft Depth-of-Field Blur */}
      <div className="pointer-events-none fixed inset-0">
        <img
          src="/assets/studio-hero.svg"
          alt=""
          className="h-full w-full object-cover object-center scale-105 blur-[3px] opacity-80"
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              'radial-gradient(circle at 50% 45%, rgba(255,240,218,0.45) 0%, rgba(53,32,29,0.52) 100%)',
          }}
        />
      </div>

      {/* Top Mode & Intro Controls */}
      <div className="relative z-10 mx-auto mb-5 flex w-full max-w-md flex-wrap items-center justify-between gap-2">
        {demoEnabled && (
        <div className="inline-flex rounded border border-sand bg-cream/95 p-0.5 shadow-sm backdrop-blur-sm">
          <button
            type="button"
            onClick={() => {
              setMode('demo');
              setErrorMsg(null);
            }}
            className={`inline-flex items-center gap-1.5 rounded-sm px-3 py-1.5 text-xs font-semibold transition-colors ${
              mode === 'demo'
                ? 'bg-terracotta text-cream'
                : 'text-mahogany hover:bg-vanilla'
            }`}
          >
            <FlaskConical className="h-3.5 w-3.5" />
            <span>Demo Mode</span>
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('live');
              setErrorMsg(null);
              void recheckBackend();
            }}
            className={`inline-flex items-center gap-1.5 rounded-sm px-3 py-1.5 text-xs font-semibold transition-colors ${
              mode === 'live'
                ? 'bg-terracotta text-cream'
                : 'text-mahogany hover:bg-vanilla'
            }`}
          >
            <Radio className="h-3.5 w-3.5" />
            <span>Live Mode</span>
          </button>
        </div>
        )}
      </div>

      {/* Centered Cream White Login Card */}
      <main className="relative z-10 mx-auto w-full max-w-md rounded-md border border-sand bg-cream/95 p-7 shadow-elevated backdrop-blur-md sm:p-8">
        <div className="border-b border-sand pb-5 text-center">
          <h1 className="mt-1.5 font-serif text-3xl font-bold tracking-[0.06em] text-mahogany">
            SMARTPACK
          </h1>
        </div>

        {mode === 'live' && (
          <div className="mt-4 rounded border border-sand bg-vanilla/70 px-3 py-2 text-xs text-mahogany">
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold">Backend Endpoint:</span>
              <code className="text-[11px]">{apiBaseUrl}</code>
            </div>
            <p
              className={`mt-1 text-[11px] font-medium ${
                backendHealth.reachable
                  ? 'text-status-compliant'
                  : 'text-status-violation'
              }`}
            >
              {backendHealth.checked
                ? backendHealth.reachable
                  ? `Connected (${backendHealth.latencyMs}ms)`
                  : 'Server not detected — ensure FastAPI (feature/backend-ocr) is running or switch to Demo Mode.'
                : 'Verifying connection...'}
            </p>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4" noValidate>
          <Input
            label="Email Address"
            type="email"
            name="email"
            autoComplete="email"
            placeholder="name@organization.in"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />

          <Input
            label="Password"
            type={showPassword ? 'text' : 'password'}
            name="password"
            autoComplete="current-password"
            placeholder="Enter your password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            rightAdornment={
              <button
                type="button"
                onClick={() => setShowPassword((s) => !s)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                className="rounded p-1 text-mahogany/70 hover:bg-vanilla hover:text-mahogany"
              >
                {showPassword ? (
                  <EyeOff className="h-4 w-4" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
              </button>
            }
          />

          <div className="flex items-center justify-between text-xs">
            <label className="inline-flex cursor-pointer items-center gap-2 text-charcoal/85">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                className="h-4 w-4 rounded border-mutedBeige accent-terracotta"
              />
              <span>Remember Me</span>
            </label>

            <button
              type="button"
              onClick={() => {
                setForgotEmail(email);
                setForgotOpen(true);
              }}
              className="font-medium text-terracotta hover:text-burntOrange hover:underline"
            >
              Forgot Password?
            </button>
          </div>

          {errorMsg && (
            <div
              role="alert"
              className="rounded border border-status-violationBorder bg-status-violationBg px-3 py-2 text-xs text-status-violation"
            >
              {errorMsg}
            </div>
          )}

          <Button
            type="submit"
            variant="primary"
            size="lg"
            loading={submitting}
            leftIcon={<Lock className="h-4 w-4" />}
            className="w-full"
          >
            Sign In
          </Button>
        </form>

        {/* Demo Role Quick Access */}
        {mode === 'demo' && (
          <div className="mt-6 border-t border-sand pt-5">
            <div className="mb-2.5 flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-mahogany/75">
                Quick Access — Demo Accounts
              </span>
              <span className="rounded bg-status-warningBg px-2 py-0.5 text-[10px] font-semibold text-status-warning">
                DEMO MODE
              </span>
            </div>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              {DEMO_ACCOUNTS.map((acct) => {
                const icon =
                  acct.user.role === 'officer' ? (
                    <ShieldCheck className="h-3.5 w-3.5 text-terracotta" />
                  ) : acct.user.role === 'shopkeeper' ? (
                    <Store className="h-3.5 w-3.5 text-terracotta" />
                  ) : (
                    <UserCog className="h-3.5 w-3.5 text-terracotta" />
                  );
                return (
                  <button
                    key={acct.user.id}
                    type="button"
                    onClick={() => handleDemoQuickSignIn(acct.user.role)}
                    className="flex flex-col items-start rounded border border-sand bg-vanilla/75 p-2.5 text-left transition-colors hover:border-burntOrange hover:bg-vanilla"
                  >
                    <div className="flex items-center gap-1.5">
                      {icon}
                      <span className="text-xs font-semibold text-mahogany">
                        {acct.label}
                      </span>
                    </div>
                    <span className="mt-1 truncate w-full text-[10px] text-charcoal/70">
                      {acct.user.email}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        <div className="mt-5 border-t border-sand pt-4 text-center text-xs text-charcoal/80">
          Need an inspector or shopkeeper account?{' '}
          <Link
            to="/register"
            className="font-semibold text-terracotta hover:text-burntOrange hover:underline"
          >
            Create Account
          </Link>
        </div>
      </main>

      <Modal
        open={forgotOpen}
        onClose={() => setForgotOpen(false)}
        title="Reset Account Password"
        subtitle="Enter your registered SmartPack email address."
      >
        <form onSubmit={handleForgotSubmit} className="space-y-4">
          <Input
            label="Email Address"
            type="email"
            value={forgotEmail}
            onChange={(e) => setForgotEmail(e.target.value)}
            placeholder="name@organization.in"
            required
          />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setForgotOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={forgotLoading}>
              Send Reset Instructions
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
