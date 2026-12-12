import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, Eye, EyeOff, ShieldAlert, UserPlus } from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Input, Select } from '../../components/common/FormControls';
import { useToast } from '../../components/common/Feedback';
import { useAppMode } from '../../contexts/AppModeContext';
import { useAuth } from '../../contexts/AuthContext';

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const { mode } = useAppMode();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState<'shopkeeper' | 'officer'>('shopkeeper');
  const [organization, setOrganization] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState<string | null>(null);

  const validate = () => {
    const next: Record<string, string> = {};
    if (fullName.trim().length < 2) next.fullName = 'Full name is required.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))
      next.email = 'Enter a valid email address.';
    if (password.length < 8)
      next.password = 'Password must be at least 8 characters.';
    if (password !== confirmPassword)
      next.confirmPassword = 'Passwords do not match.';
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setServerError(null);
    if (!validate()) return;

    setSubmitting(true);
    try {
      const res = await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        role,
        ...(role === 'shopkeeper'
          ? { store_name: organization.trim() || undefined }
          : { department: organization.trim() || undefined }),
      });
      pushToast('Registration Submitted', res.message, 'success');
      navigate('/login');
    } catch (err: unknown) {
      setServerError(
        (err as { message?: string })?.message || 'Unable to complete registration.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen flex flex-col justify-center bg-ivory px-4 py-10 sm:px-6">
      <div className="pointer-events-none fixed inset-0">
        <img
          src="/assets/studio-hero.svg"
          alt=""
          className="h-full w-full object-cover scale-105 blur-[3px] opacity-75"
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              'radial-gradient(circle at 50% 45%, rgba(255,240,218,0.48) 0%, rgba(53,32,29,0.54) 100%)',
          }}
        />
      </div>

      <main className="relative z-10 mx-auto w-full max-w-lg rounded-md border border-sand bg-cream/95 p-7 shadow-elevated backdrop-blur-md sm:p-8">
        <div className="mb-5 flex items-center justify-between">
          <Link
            to="/login"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-terracotta hover:text-burntOrange"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            <span>Back to Sign In</span>
          </Link>
          <span className="rounded border border-sand bg-vanilla px-2.5 py-0.5 text-[11px] font-semibold text-mahogany">
            {mode === 'demo' ? 'DEMO MODE' : 'LIVE API'}
          </span>
        </div>

        <p className="editorial-kicker">Account Onboarding</p>
        <h1 className="mt-1 font-serif text-2xl font-bold text-mahogany">
          Create SmartPack Account
        </h1>
        <p className="mt-1 text-xs text-charcoal/75">
          Register as a Shopkeeper or Customs Officer. Administrator roles are provisioned
          exclusively by authorized system administrators.
        </p>

        <div className="mt-4 flex items-start gap-2.5 rounded border border-sand bg-vanilla/70 px-3 py-2.5 text-xs text-mahogany">
          <ShieldAlert className="h-4 w-4 shrink-0 text-burntOrange mt-0.5" />
          <span>
            Self-assignment of the <strong>Admin</strong> role is disabled for security
            compliance.
          </span>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4" noValidate>
          <Input
            label="Full Name"
            name="fullName"
            placeholder="e.g. Ananya Sharma"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            error={errors.fullName}
            required
          />

          <Input
            label="Email Address"
            type="email"
            name="email"
            placeholder="ananya@enterprise.in"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={errors.email}
            required
          />

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Select
              label="Portal Role"
              name="role"
              value={role}
              onChange={(e) => setRole(e.target.value as 'shopkeeper' | 'officer')}
              options={[
                { value: 'shopkeeper', label: 'Shopkeeper' },
                { value: 'officer', label: 'Customs Officer' },
              ]}
            />

            <Input
              label={role === 'shopkeeper' ? 'Store Name' : 'Customs Unit / Port'}
              name="organization"
              placeholder={
                role === 'shopkeeper' ? 'e.g. Sahyadri Mart' : 'e.g. Nhava Sheva ICD'
              }
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Input
              label="Password"
              type={showPassword ? 'text' : 'password'}
              name="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={errors.password}
              placeholder="Minimum 8 characters"
              required
              rightAdornment={
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="rounded p-1 text-mahogany/70 hover:bg-vanilla"
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              }
            />

            <Input
              label="Confirm Password"
              type={showPassword ? 'text' : 'password'}
              name="confirmPassword"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              error={errors.confirmPassword}
              placeholder="Re-enter password"
              required
            />
          </div>

          {serverError && (
            <div className="rounded border border-status-violationBorder bg-status-violationBg px-3 py-2 text-xs text-status-violation">
              {serverError}
            </div>
          )}

          <Button
            type="submit"
            variant="primary"
            size="lg"
            loading={submitting}
            leftIcon={<UserPlus className="h-4 w-4" />}
            className="w-full"
          >
            Create Account
          </Button>
        </form>
      </main>
    </div>
  );
};
