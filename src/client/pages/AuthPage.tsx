import React, { useState } from 'react';
import { BarChart3, Eye, EyeOff, Lock, Mail, ShieldCheck } from 'lucide-react';
import { signIn } from '../api';
import { Alert, Badge, Card } from '../components/UiPrimitives';
import type { AuthUser } from '../../shared/types';

export function AuthPage({
  authMode,
  onSignedIn,
}: {
  authMode: 'supabase' | 'local';
  onSignedIn: (user: AuthUser) => void;
}) {
  const [email, setEmail] = useState(authMode === 'local' ? 'researcher@arogyadristhi.local' : '');
  const [password, setPassword] = useState(authMode === 'local' ? 'demo-access' : '');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError('Please enter both your email address and password.');
      return;
    }
    setLoading(true);
    try {
      const res = await signIn(email.trim(), password);
      onSignedIn(res.user);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Sign-in failed. Check your credentials and network connection.',
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Gateway Header */}
      <div
        className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b"
        style={{ borderColor: 'var(--ad-border)' }}
      >
        <div>
          <p className="text-[12px] font-semibold uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
            Session Access Gateway
          </p>
          <h1 className="text-[28px] sm:text-[30px] font-bold leading-[1.2] m-0">
            Arogya Dristhi Sign In
          </h1>
        </div>
        <Badge
          text={authMode === 'supabase' ? 'Supabase Identity Authentication' : 'Local In-Memory Session Mode'}
          variant="info"
        />
      </div>

      {/* 12-Column Stitch Auth Grid: 7 Cols Sign In + 5 Cols Context */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7">
          <Card>
            <div className="flex flex-wrap items-start justify-between gap-3 mb-5">
              <div className="flex items-center gap-3">
                <img
                  src="/assets/logo_navbar.png"
                  alt="Arogya Dristhi"
                  width={44}
                  height={44}
                  className="w-11 h-11 object-contain shrink-0"
                />
                <div>
                  <h2 className="text-[20px] font-semibold leading-[1.3] m-0 flex items-center gap-2">
                    <Lock size={19} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
                    <span>Sign in to continue</span>
                  </h2>
                  <p className="text-[14px] m-0 mt-0.5" style={{ color: 'var(--ad-muted)' }}>
                    Access separate cardiovascular, diabetes, and lifestyle educational modules.
                  </p>
                </div>
              </div>
            </div>

            {authMode === 'local' && (
              <div className="mb-4">
                <Alert
                  title="Local demonstration session active"
                  message="Supabase credentials are not configured in this environment, so session sign-in runs locally in memory."
                  variant="info"
                />
              </div>
            )}

            {error && (
              <div className="mb-4">
                <Alert title="Sign-in failed" message={error} variant="error" />
              </div>
            )}

            <form onSubmit={handleSubmit} noValidate className="space-y-4">
              <div>
                <label htmlFor="signin-email" className="block text-[14px] font-semibold mb-1.5">
                  Email address
                </label>
                <div className="relative flex items-center">
                  <Mail
                    size={17}
                    aria-hidden="true"
                    className="absolute left-3 pointer-events-none"
                    style={{ color: 'var(--ad-muted)' }}
                  />
                  <input
                    id="signin-email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="ad-input pl-10"
                    disabled={loading}
                    required
                  />
                </div>
              </div>

              <div>
                <label htmlFor="signin-password" className="block text-[14px] font-semibold mb-1.5">
                  Password
                </label>
                <div className="relative flex items-center">
                  <Lock
                    size={17}
                    aria-hidden="true"
                    className="absolute left-3 pointer-events-none"
                    style={{ color: 'var(--ad-muted)' }}
                  />
                  <input
                    id="signin-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="ad-input pl-10 pr-12"
                    disabled={loading}
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute right-1 min-w-[40px] min-h-[40px] inline-flex items-center justify-center rounded-[6px] bg-transparent border-0 cursor-pointer"
                    style={{ color: 'var(--ad-muted)' }}
                  >
                    {showPassword ? <EyeOff size={17} aria-hidden="true" /> : <Eye size={17} aria-hidden="true" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                aria-busy={loading}
                className="ad-btn ad-btn-primary w-full mt-2"
              >
                {loading ? 'Signing in...' : 'Sign in'}
              </button>
            </form>
          </Card>
        </div>

        <div className="lg:col-span-5 space-y-4">
          <Card>
            <div className="flex items-start gap-3 mb-3">
              <div
                className="w-10 h-10 rounded-[10px] flex items-center justify-center shrink-0"
                style={{ backgroundColor: 'var(--ad-surface-container)', color: 'var(--ad-primary)' }}
              >
                <ShieldCheck size={20} aria-hidden="true" />
              </div>
              <div>
                <h2 className="text-[18px] font-semibold leading-[1.3] m-0">
                  Data Isolation Protocol
                </h2>
                <p className="text-[13px] m-0" style={{ color: 'var(--ad-muted)' }}>
                  Identity verification only
                </p>
              </div>
            </div>
            <div className="ad-panel-low p-3.5 text-[14px] leading-relaxed mb-3">
              Authentication verifies session access only. Health inputs, uploaded reports,
              predictions, and explanations are never transmitted to Supabase or persistent storage.
            </div>
            <p className="text-[13px] m-0" style={{ color: 'var(--ad-muted)' }}>
              {authMode === 'supabase'
                ? 'Credentials are sent directly to Supabase Auth over HTTPS solely for session sign-in.'
                : 'Session tokens remain ephemeral in local server memory for this run.'}
            </p>
          </Card>

          <Card>
            <div className="flex items-start gap-3 mb-3">
              <div
                className="w-10 h-10 rounded-[10px] flex items-center justify-center shrink-0"
                style={{ backgroundColor: 'var(--ad-surface-container)', color: 'var(--ad-primary)' }}
              >
                <BarChart3 size={20} aria-hidden="true" />
              </div>
              <div>
                <h2 className="text-[18px] font-semibold leading-[1.3] m-0">
                  Educational Scope &amp; Model Limits
                </h2>
                <p className="text-[13px] m-0" style={{ color: 'var(--ad-muted)' }}>
                  Non-diagnostic research prototype
                </p>
              </div>
            </div>
            <p className="text-[14px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
              Each module reports its study cohort, model version, calibration status, and
              explanation scope separately. Do not use model outputs for diagnosis or treatment.
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}
