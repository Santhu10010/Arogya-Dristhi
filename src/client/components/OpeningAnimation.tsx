import React, { useEffect } from 'react';

export function OpeningAnimation({ onComplete }: { onComplete: () => void }) {
  useEffect(() => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const timeout = window.setTimeout(onComplete, reducedMotion ? 0 : 2200);
    return () => window.clearTimeout(timeout);
  }, [onComplete]);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-6" style={{ backgroundColor: 'var(--ad-bg)', color: 'var(--ad-text)' }} role="status" aria-label="Opening Arogya Dristhi">
      <style>{`
        @keyframes ad-opening { 0% { opacity: 0; transform: scale(.88); } 45%, 75% { opacity: 1; transform: scale(1); } 100% { opacity: 0; transform: scale(1.03); } }
        .ad-opening-brand { animation: ad-opening 2.2s ease-in-out both; }
        @media (prefers-reduced-motion: reduce) { .ad-opening-brand { animation: none; } }
      `}</style>
      <div className="ad-opening-brand flex flex-col items-center gap-5">
        <img src="/assets/logo_symbol.png" alt="" className="w-48 h-48 sm:w-64 sm:h-64 max-w-full object-contain" />
        <span className="text-2xl font-bold tracking-tight">Arogya Dristhi</span>
      </div>
    </div>
  );
}
