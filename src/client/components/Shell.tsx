import React, { useState } from 'react';
import {
  Activity,
  BarChart3,
  Droplets,
  Footprints,
  HeartPulse,
  Home,
  Info,
  LogOut,
  Menu,
  Moon,
  ShieldCheck,
  Sun,
  X,
} from 'lucide-react';
import type { AuthUser, DomainKey } from '../../shared/types';
import type { RevealOrigin, ThemeMode } from '../themeReveal';

export type RouteKey = 'home' | 'cardiovascular' | 'diabetes' | 'lifestyle' | 'about';

const NAV_ITEMS: Array<{ key: RouteKey; label: string; icon: React.ReactNode }> = [
  { key: 'home', label: 'Home', icon: <Home size={16} aria-hidden="true" /> },
  {
    key: 'cardiovascular',
    label: 'Cardiovascular',
    icon: <HeartPulse size={16} aria-hidden="true" />,
  },
  { key: 'diabetes', label: 'Diabetes', icon: <Droplets size={16} aria-hidden="true" /> },
  { key: 'lifestyle', label: 'Lifestyle', icon: <Footprints size={16} aria-hidden="true" /> },
  {
    key: 'about',
    label: 'About This Model',
    icon: <BarChart3 size={16} aria-hidden="true" />,
  },
];

export function Shell({
  activeRoute,
  onNavigate,
  onOpenAbout,
  themeMode,
  onChangeTheme,
  user,
  onSignOut,
  showNavLinks = true,
  children,
}: {
  activeRoute: RouteKey;
  onNavigate: (route: RouteKey) => void;
  onOpenAbout?: (domainKey: DomainKey) => void;
  themeMode: ThemeMode;
  onChangeTheme: (theme: ThemeMode, origin: RevealOrigin) => void;
  user: AuthUser | null;
  onSignOut?: () => void;
  showNavLinks?: boolean;
  children: React.ReactNode;
}) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const currentYear = new Date().getFullYear();

  const handleNav = (route: RouteKey) => {
    setMobileMenuOpen(false);
    onNavigate(route);
  };

  const handleOpenAbout = (domainKey: DomainKey) => {
    setMobileMenuOpen(false);
    if (onOpenAbout) {
      onOpenAbout(domainKey);
    } else {
      onNavigate('about');
    }
  };

  const handleSetTheme = (target: ThemeMode, event: React.MouseEvent<HTMLButtonElement>) => {
    if (themeMode === target) return;
    // Keyboard-generated clicks have no pointer position.
    if (event.detail === 0) {
      const button = event.currentTarget.getBoundingClientRect();
      onChangeTheme(target, { x: button.left + button.width / 2, y: button.top + button.height / 2 });
      return;
    }
    onChangeTheme(target, { x: event.clientX, y: event.clientY });
  };

  const initials = user?.email
    ? user.email
        .split('@')[0]
        .slice(0, 2)
        .toUpperCase()
    : 'AD';

  return (
    <div
      className="min-h-screen flex flex-col"
      style={{ backgroundColor: 'var(--ad-bg)', color: 'var(--ad-text)' }}
    >
      {/* Top Educational Banner */}
      <div
        className="w-full border-b px-4 sm:px-6 py-1.5"
        style={{
          backgroundColor: 'var(--ad-surface-high)',
          borderColor: 'var(--ad-border)',
        }}
      >
        <div className="max-w-[1440px] mx-auto flex flex-wrap items-center justify-between gap-2 text-[12px]">
          <div className="flex items-center gap-2 min-w-0">
            <Info size={14} aria-hidden="true" className="shrink-0" style={{ color: 'var(--ad-primary)' }} />
            <span className="font-semibold tracking-wide truncate" style={{ color: 'var(--ad-text)' }}>
              HEALTH-AWARENESS INFORMATION · NOT FOR CLINICAL DIAGNOSTIC USE
            </span>
          </div>
          <span className="hidden md:inline font-mono-code" style={{ color: 'var(--ad-muted)' }}>
            Session compute: In-memory only · No health inputs stored
          </span>
        </div>
      </div>

      {/* Sticky Glass Navigation Header */}
      <header
        className="sticky top-0 z-40 w-full border-b backdrop-blur-md"
        style={{
          backgroundColor: 'var(--ad-header-glass)',
          borderColor: 'var(--ad-border)',
        }}
      >
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 h-14 lg:h-16 flex items-center justify-between gap-4">
          {/* Zone 1: Brand Wordmark */}
          <button
            type="button"
            onClick={() => (showNavLinks ? handleNav('home') : undefined)}
            className="flex items-center gap-2.5 bg-transparent border-0 p-0 cursor-pointer shrink-0 text-left"
            style={{ color: 'var(--ad-text)', cursor: showNavLinks ? 'pointer' : 'default' }}
          >
            <img
              src="/assets/logo_navbar.png"
              alt=""
              width={28}
              height={28}
              className="w-7 h-7 object-contain shrink-0"
              onError={(e) => {
                (e.currentTarget as HTMLImageElement).style.display = 'none';
              }}
            />
            <span className="text-[18px] font-bold tracking-tight whitespace-nowrap shrink-0">
              Arogya Dristhi
            </span>
          </button>

          {/* Zone 2: Primary Nav Links */}
          {showNavLinks && (
            <nav
              aria-label="Primary navigation"
              className="hidden lg:flex items-center gap-1 flex-1 justify-center"
            >
              {NAV_ITEMS.map((item) => {
                const active = activeRoute === item.key;
                return (
                  <button
                    key={item.key}
                    type="button"
                    onClick={() => handleNav(item.key)}
                    aria-current={active ? 'page' : undefined}
                    className="inline-flex items-center gap-1.5 min-h-[40px] px-3 rounded-[8px] border cursor-pointer text-[14px] whitespace-nowrap shrink-0 transition-colors"
                    style={{
                      backgroundColor: active ? 'var(--ad-surface-container)' : 'transparent',
                      borderColor: active ? 'var(--ad-border)' : 'transparent',
                      color: active ? 'var(--ad-primary)' : 'var(--ad-text)',
                      fontWeight: active ? 600 : 500,
                    }}
                  >
                    {item.icon}
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </nav>
          )}

          {/* Zone 3: Theme Switcher + Session Controls */}
          <div className="flex items-center gap-2.5 shrink-0">
            <div
              role="group"
              aria-label="Color theme"
              className="inline-flex items-center p-0.5 rounded-[8px] border"
              style={{
                backgroundColor: 'var(--ad-surface-low)',
                borderColor: 'var(--ad-border)',
              }}
            >
              <button
                type="button"
                onClick={(event) => handleSetTheme('light', event)}
                aria-pressed={themeMode === 'light'}
                aria-label="Light mode"
                className="inline-flex items-center gap-1 min-h-[36px] px-2.5 rounded-[6px] border-0 cursor-pointer text-[13px] font-medium whitespace-nowrap shrink-0 transition-colors"
                style={{
                  backgroundColor: themeMode === 'light' ? 'var(--ad-surface)' : 'transparent',
                  color: themeMode === 'light' ? 'var(--ad-primary)' : 'var(--ad-muted)',
                  boxShadow: themeMode === 'light' ? 'var(--ad-shadow-1)' : 'none',
                }}
              >
                <Sun size={14} aria-hidden="true" />
                <span className="hidden sm:inline">Light</span>
              </button>
              <button
                type="button"
                onClick={(event) => handleSetTheme('dark', event)}
                aria-pressed={themeMode === 'dark'}
                aria-label="Dark mode"
                className="inline-flex items-center gap-1 min-h-[36px] px-2.5 rounded-[6px] border-0 cursor-pointer text-[13px] font-medium whitespace-nowrap shrink-0 transition-colors"
                style={{
                  backgroundColor: themeMode === 'dark' ? 'var(--ad-surface-high)' : 'transparent',
                  color: themeMode === 'dark' ? 'var(--ad-primary)' : 'var(--ad-muted)',
                }}
              >
                <Moon size={14} aria-hidden="true" />
                <span className="hidden sm:inline">Dark</span>
              </button>
            </div>

            {user && (
              <div
                className="hidden xl:flex items-center gap-2 pl-2 border-l"
                style={{ borderColor: 'var(--ad-border)' }}
              >
                <div className="text-right leading-tight">
                  <div className="text-[12px] font-medium max-w-[160px] truncate">{user.email}</div>
                  <div className="text-[11px] font-mono-code" style={{ color: 'var(--ad-muted)' }}>
                    {user.mode === 'supabase' ? 'Supabase Auth' : 'Local Session'}
                  </div>
                </div>
                <span
                  aria-hidden="true"
                  className="w-8 h-8 rounded-full flex items-center justify-center text-[11px] font-mono-code font-bold border"
                  style={{
                    backgroundColor: 'var(--ad-info-bg)',
                    borderColor: 'var(--ad-primary)',
                    color: 'var(--ad-primary)',
                  }}
                >
                  {initials}
                </span>
              </div>
            )}

            {user && onSignOut && (
              <button
                type="button"
                onClick={onSignOut}
                aria-label="Sign out"
                className="hidden sm:inline-flex items-center gap-1.5 min-h-[40px] px-3 rounded-[8px] border cursor-pointer text-[13px] font-semibold whitespace-nowrap shrink-0"
                style={{
                  backgroundColor: 'var(--ad-surface-container)',
                  borderColor: 'var(--ad-border)',
                  color: 'var(--ad-text)',
                }}
              >
                <LogOut size={15} aria-hidden="true" />
                <span>Sign out</span>
              </button>
            )}

            {showNavLinks && (
              <button
                type="button"
                onClick={() => setMobileMenuOpen((v) => !v)}
                aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
                aria-expanded={mobileMenuOpen}
                className="lg:hidden inline-flex items-center justify-center min-w-[44px] min-h-[44px] rounded-[8px] border cursor-pointer"
                style={{
                  backgroundColor: 'var(--ad-surface-container)',
                  borderColor: 'var(--ad-border)',
                  color: 'var(--ad-text)',
                }}
              >
                {mobileMenuOpen ? <X size={20} aria-hidden="true" /> : <Menu size={20} aria-hidden="true" />}
              </button>
            )}
          </div>
        </div>

        {/* Mobile navigation drawer */}
        {showNavLinks && mobileMenuOpen && (
          <nav
            aria-label="Mobile navigation"
            className="lg:hidden border-t px-4 py-3 flex flex-col gap-1"
            style={{
              backgroundColor: 'var(--ad-surface)',
              borderColor: 'var(--ad-border)',
            }}
          >
            {NAV_ITEMS.map((item) => {
              const active = activeRoute === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => handleNav(item.key)}
                  aria-current={active ? 'page' : undefined}
                  className="flex items-center gap-3 w-full text-left min-h-[44px] px-3 rounded-[8px] border-0 cursor-pointer text-[15px]"
                  style={{
                    backgroundColor: active ? 'var(--ad-surface-container)' : 'transparent',
                    color: active ? 'var(--ad-primary)' : 'var(--ad-text)',
                    fontWeight: active ? 600 : 500,
                    borderLeft: active ? '3px solid var(--ad-primary)' : '3px solid transparent',
                  }}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </button>
              );
            })}
            {user && onSignOut && (
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  onSignOut();
                }}
                className="flex items-center gap-3 w-full text-left min-h-[44px] px-3 rounded-[8px] bg-transparent border-0 cursor-pointer text-[15px] mt-1 pt-2"
                style={{
                  color: 'var(--ad-text)',
                  borderTop: '1px solid var(--ad-border)',
                }}
              >
                <LogOut size={16} aria-hidden="true" />
                <span>Sign out ({user.email})</span>
              </button>
            )}
          </nav>
        )}
      </header>

      {/* Main Content Workspace */}
      <main className="flex-1 w-full max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        {children}
      </main>

      {/* Structured 3-Column Academic Footer */}
      <footer
        className="w-full border-t mt-8"
        style={{
          backgroundColor: 'var(--ad-surface-low)',
          borderColor: 'var(--ad-border)',
        }}
      >
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
            <div className="md:col-span-2 space-y-3">
              <div className="flex items-center gap-2 font-semibold text-[15px]">
                <ShieldCheck size={18} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
                <span>Arogya Dristhi · Educational Health-Awareness Notice</span>
              </div>
              <p className="text-[14px] m-0 leading-relaxed max-w-[62ch]" style={{ color: 'var(--ad-muted)' }}>
                An educational prototype with separate cardiovascular, diabetes, and lifestyle modules.
                Outputs explain model behavior and limitations; they do not diagnose, treat, or replace
                qualified clinical judgment.
              </p>
              <div
                className="p-3 rounded-[8px] border text-[13px]"
                style={{
                  backgroundColor: 'var(--ad-surface-container)',
                  borderColor: 'var(--ad-border)',
                  color: 'var(--ad-muted)',
                }}
              >
                <strong style={{ color: 'var(--ad-text)' }}>Temporary Session Handling:</strong>{' '}
                Authentication verifies session access only. Entered health values and uploaded reports
                remain temporary in session memory and are not stored.
              </div>
            </div>

            {showNavLinks && (
              <>
                <div className="space-y-2">
                  <p className="text-[12px] font-semibold uppercase tracking-wider m-0" style={{ color: 'var(--ad-muted)' }}>
                    Assessment Modules
                  </p>
                  <div className="flex flex-col items-start gap-1">
                    <button
                      type="button"
                      onClick={() => handleNav('home')}
                      className="ad-btn-tertiary text-left text-[14px] py-1 px-0 border-0 cursor-pointer"
                    >
                      Home &amp; Module Overview
                    </button>
                    <button
                      type="button"
                      onClick={() => handleNav('cardiovascular')}
                      className="ad-btn-tertiary text-left text-[14px] py-1 px-0 border-0 cursor-pointer"
                    >
                      Cardiovascular Check
                    </button>
                    <button
                      type="button"
                      onClick={() => handleNav('diabetes')}
                      className="ad-btn-tertiary text-left text-[14px] py-1 px-0 border-0 cursor-pointer"
                    >
                      Diabetes Check (NHANES)
                    </button>
                    <button
                      type="button"
                      onClick={() => handleNav('lifestyle')}
                      className="ad-btn-tertiary text-left text-[14px] py-1 px-0 border-0 cursor-pointer"
                    >
                      Lifestyle Check (NHANES)
                    </button>
                  </div>
                </div>

                <div className="space-y-2">
                  <p className="text-[12px] font-semibold uppercase tracking-wider m-0" style={{ color: 'var(--ad-muted)' }}>
                    Model Registry &amp; Evidence
                  </p>
                  <div className="flex flex-col items-start gap-1">
                    <button
                      type="button"
                      onClick={() => handleOpenAbout('cardiovascular')}
                      className="ad-btn-tertiary text-left text-[14px] py-1 px-0 border-0 cursor-pointer"
                    >
                      Cleveland UCI Model Card
                    </button>
                    <button
                      type="button"
                      onClick={() => handleOpenAbout('diabetes')}
                      className="ad-btn-tertiary text-left text-[14px] py-1 px-0 border-0 cursor-pointer"
                    >
                      NHANES Diabetes Evaluation
                    </button>
                    <button
                      type="button"
                      onClick={() => handleOpenAbout('lifestyle')}
                      className="ad-btn-tertiary text-left text-[14px] py-1 px-0 border-0 cursor-pointer"
                    >
                      NHANES Lifestyle Evaluation
                    </button>
                    <button
                      type="button"
                      onClick={() => handleNav('about')}
                      className="ad-btn-tertiary text-left text-[14px] py-1 px-0 border-0 cursor-pointer inline-flex items-center gap-1.5"
                    >
                      <Activity size={14} aria-hidden="true" />
                      <span>How Models Were Developed</span>
                    </button>
                  </div>
                </div>
              </>
            )}
          </div>

          <div
            className="pt-4 border-t flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 text-[13px]"
            style={{ borderColor: 'var(--ad-border)', color: 'var(--ad-muted)' }}
          >
            <span>Arogya Dristhi Health-Awareness Prototype · {currentYear}</span>
            <span>Educational &amp; academic evaluation use only</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
