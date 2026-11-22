import React from 'react';
import { ArrowRight, Layers, ShieldCheck, SlidersHorizontal } from 'lucide-react';

export function IntroPage({ onContinue }: { onContinue: () => void }) {
  return (
    <div
      className="min-h-screen flex flex-col items-center justify-center px-4 py-10"
      style={{ backgroundColor: 'var(--ad-bg)', color: 'var(--ad-text)' }}
    >
      <div className="w-full max-w-[960px] flex flex-col items-center space-y-6">
        <div
          className="w-full aspect-video max-h-[380px] flex items-center justify-center rounded-[16px] p-6"
          style={{
            backgroundColor: 'var(--ad-surface)',
            border: '1px solid var(--ad-border)',
            boxShadow: 'var(--ad-shadow-1)',
          }}
        >
          <img
            src="/assets/logo_symbol.png"
            alt="Arogya Dristhi logo"
            className="max-w-full max-h-full object-contain"
          />
        </div>

        <div className="text-center space-y-2 max-w-[64ch]">
          <h1 className="text-[30px] sm:text-[36px] font-bold leading-[1.15] tracking-tight m-0">
            Arogya Dristhi
          </h1>
          <p className="text-[17px] leading-[1.55] m-0" style={{ color: 'var(--ad-muted)' }}>
            An educational health-awareness prototype with separate cardiovascular, diabetes, and
            lifestyle modules. Not a diagnostic device or medical advice.
          </p>
        </div>

        <div className="w-full grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div className="ad-card p-4 space-y-1">
            <div className="flex items-center gap-2 text-[14px] font-semibold">
              <Layers size={16} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
              <span>Separate Domain Models</span>
            </div>
            <p className="text-[13px] m-0" style={{ color: 'var(--ad-muted)' }}>
              Independent study cohorts and pipelines—never combined into one score.
            </p>
          </div>
          <div className="ad-card p-4 space-y-1">
            <div className="flex items-center gap-2 text-[14px] font-semibold">
              <SlidersHorizontal size={16} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
              <span>SHAP &amp; LIME Explanations</span>
            </div>
            <p className="text-[13px] m-0" style={{ color: 'var(--ad-muted)' }}>
              Shows how entered features moved each model output, without causal claims.
            </p>
          </div>
          <div className="ad-card p-4 space-y-1">
            <div className="flex items-center gap-2 text-[14px] font-semibold">
              <ShieldCheck size={16} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
              <span>Temporary Session Memory</span>
            </div>
            <p className="text-[13px] m-0" style={{ color: 'var(--ad-muted)' }}>
              Values and uploaded reports remain in memory only during your active check.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onContinue}
          className="ad-btn ad-btn-primary w-full sm:w-auto px-8"
        >
          <span>Continue to Arogya Dristhi</span>
          <ArrowRight size={18} aria-hidden="true" />
        </button>
      </div>
    </div>
  );
}
