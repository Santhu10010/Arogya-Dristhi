import React, { useCallback, useEffect, useLayoutEffect, useState } from 'react';
import {
  fetchDomains,
  getAuthConfig,
  getStoredToken,
  setStoredToken,
  signOut,
  verifySession,
} from './client/api';
import { Shell, type RouteKey } from './client/components/Shell';
import { OpeningAnimation } from './client/components/OpeningAnimation';
import { Alert, Card, ConfirmDialog } from './client/components/UiPrimitives';
import { AboutPage } from './client/pages/AboutPage';
import { AuthPage } from './client/pages/AuthPage';
import { CardiovascularPage } from './client/pages/CardiovascularPage';
import { DiabetesPage } from './client/pages/DiabetesPage';
import { HomePage } from './client/pages/HomePage';
import { IntroPage } from './client/pages/IntroPage';
import { LifestylePage } from './client/pages/LifestylePage';
import { revealTheme, type RevealOrigin, type ThemeMode } from './client/themeReveal';
import type { AuthUser, DomainKey, ModuleDetails } from './shared/types';

export function App() {
  const [openingComplete, setOpeningComplete] = useState(false);
  const finishOpening = useCallback(() => setOpeningComplete(true), []);
  const [sessionAnimation, setSessionAnimation] = useState(false);
  const finishSessionAnimation = useCallback(() => setSessionAnimation(false), []);
  const [themeMode, setThemeMode] = useState<ThemeMode>('light');
  const [introDismissed, setIntroDismissed] = useState(() => {
    if (typeof window === 'undefined') return false;
    return new URLSearchParams(window.location.search).get('autostart') === '1';
  });

  const [authMode, setAuthMode] = useState<'supabase' | 'local'>('local');
  const [user, setUser] = useState<AuthUser | null>(null);
  const [authChecking, setAuthChecking] = useState(true);

  const [modules, setModules] = useState<ModuleDetails[]>([]);
  const [loadingModules, setLoadingModules] = useState(false);
  const [modulesError, setModulesError] = useState<string | null>(null);

  const [activeRoute, setActiveRoute] = useState<RouteKey>('home');
  const [aboutInitialDomain, setAboutInitialDomain] = useState<DomainKey>('cardiovascular');
  const [signOutDialogOpen, setSignOutDialogOpen] = useState(false);

  useLayoutEffect(() => {
    document.documentElement.setAttribute('data-theme', themeMode);
  }, [themeMode]);

  const handleThemeChange = (theme: ThemeMode, origin: RevealOrigin) => {
    revealTheme(origin, () => setThemeMode(theme));
  };

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, [activeRoute]);

  const loadDomains = useCallback(async () => {
    setLoadingModules(true);
    setModulesError(null);
    try {
      const res = await fetchDomains();
      setModules(res.items || []);
    } catch (err) {
      const status = (err as { status?: number })?.status;
      if (status === 401) {
        setStoredToken(null);
        setUser(null);
      } else {
        setModulesError(err instanceof Error ? err.message : 'Unable to load domain modules.');
      }
    } finally {
      setLoadingModules(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function bootstrap() {
      try {
        const cfg = await getAuthConfig();
        if (active) setAuthMode(cfg.auth_mode);
      } catch {
        // Fallback to local
      }

      const token = getStoredToken();
      if (token) {
        try {
          const sessionRes = await verifySession();
          if (active) {
            setUser(sessionRes.user);
          }
        } catch {
          setStoredToken(null);
        }
      }
      if (active) setAuthChecking(false);
    }
    bootstrap();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (user) {
      loadDomains();
    } else {
      setModules([]);
    }
  }, [user, loadDomains]);

  const handleSignedIn = (signedInUser: AuthUser) => {
    setSessionAnimation(true);
    setUser(signedInUser);
    setActiveRoute('home');
  };

  const handleConfirmSignOut = async () => {
    setSignOutDialogOpen(false);
    try {
      await signOut();
    } catch {
      // The sign-out request clears the local token even when the API is unreachable.
    }
    setUser(null);
    setActiveRoute('home');
    setIntroDismissed(true);
    setSessionAnimation(true);
  };

  const openAboutForDomain = (domainKey: DomainKey) => {
    setAboutInitialDomain(domainKey);
    setActiveRoute('about');
  };

  if (!openingComplete) {
    return <OpeningAnimation onComplete={finishOpening} />;
  }

  if (sessionAnimation) {
    return <OpeningAnimation onComplete={finishSessionAnimation} />;
  }

  if (!introDismissed && !user) {
    return <IntroPage onContinue={() => setIntroDismissed(true)} />;
  }

  if (authChecking) {
    return (
      <Shell
        activeRoute="home"
        onNavigate={setActiveRoute}
        themeMode={themeMode}
        onChangeTheme={handleThemeChange}
        user={null}
        showNavLinks={false}
      >
        <Card>
          <p className="text-[16px] m-0">Checking session status...</p>
        </Card>
      </Shell>
    );
  }

  if (!user) {
    return (
      <Shell
        activeRoute="home"
        onNavigate={setActiveRoute}
        themeMode={themeMode}
        onChangeTheme={handleThemeChange}
        user={null}
        showNavLinks={false}
      >
        <AuthPage authMode={authMode} onSignedIn={handleSignedIn} />
      </Shell>
    );
  }

  const cardioModule = modules.find((m) => m.domain_key === 'cardiovascular');
  const diabetesModule = modules.find((m) => m.domain_key === 'diabetes');
  const lifestyleModule = modules.find((m) => m.domain_key === 'lifestyle');

  return (
    <Shell
      activeRoute={activeRoute}
      onNavigate={setActiveRoute}
      onOpenAbout={openAboutForDomain}
      themeMode={themeMode}
      onChangeTheme={handleThemeChange}
      user={user}
      onSignOut={() => setSignOutDialogOpen(true)}
      showNavLinks
    >
      {loadingModules ? (
        <Card>
          <p className="text-[16px] m-0">Loading Arogya Dristhi learning modules...</p>
        </Card>
      ) : modulesError ? (
        <div className="space-y-4">
          <Alert title="Failed to load modules" message={modulesError} variant="error" />
          <button type="button" onClick={loadDomains} className="ad-btn ad-btn-primary">
            Retry
          </button>
        </div>
      ) : (
        <>
          {activeRoute === 'home' && (
            <HomePage
              modules={modules}
              onNavigate={setActiveRoute}
              onOpenAbout={openAboutForDomain}
            />
          )}

          {activeRoute === 'cardiovascular' && cardioModule && (
            <CardiovascularPage
              module={cardioModule}
              onNavigate={setActiveRoute}
              onOpenAbout={() => openAboutForDomain('cardiovascular')}
            />
          )}

          {activeRoute === 'diabetes' && diabetesModule && (
            <DiabetesPage
              module={diabetesModule}
              onNavigate={setActiveRoute}
              onOpenAbout={() => openAboutForDomain('diabetes')}
            />
          )}

          {activeRoute === 'lifestyle' && lifestyleModule && (
            <LifestylePage
              module={lifestyleModule}
              onNavigate={setActiveRoute}
              onOpenAbout={() => openAboutForDomain('lifestyle')}
            />
          )}

          {activeRoute === 'about' && (
            <AboutPage modules={modules} initialDomain={aboutInitialDomain} />
          )}
        </>
      )}

      <ConfirmDialog
        open={signOutDialogOpen}
        title="Sign out of Arogya Dristhi?"
        message="Any temporary health inputs or estimates in your current session will be cleared."
        confirmLabel="Sign out"
        cancelLabel="Stay signed in"
        onConfirm={handleConfirmSignOut}
        onCancel={() => setSignOutDialogOpen(false)}
      />
    </Shell>
  );
}

export default App;
