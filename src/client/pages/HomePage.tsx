import React from 'react';
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Droplets,
  Edit3,
  Eye,
  FileCode2,
  Footprints,
  HeartPulse,
  ShieldCheck,
} from 'lucide-react';
import { Alert, Badge, Card } from '../components/UiPrimitives';
import type { DomainKey, ModuleDetails } from '../../shared/types';
import type { RouteKey } from '../components/Shell';

const DOMAIN_ORDER: DomainKey[] = ['cardiovascular', 'diabetes', 'lifestyle'];

function getDomainIcon(domainKey: DomainKey) {
  switch (domainKey) {
    case 'cardiovascular':
      return <HeartPulse size={22} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />;
    case 'diabetes':
      return <Droplets size={22} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />;
    case 'lifestyle':
      return <Footprints size={22} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />;
  }
}

function getModuleRocAuc(mod: ModuleDetails | undefined): number | null {
  const evalItem = mod?.evaluations?.[0];
  if (!evalItem) return null;
  const fromList = evalItem.metrics?.find((m) => m.metric_key === 'roc_auc')?.metric_value;
  if (typeof fromList === 'number') return fromList;
  return typeof evalItem.roc_auc === 'number' ? evalItem.roc_auc : null;
}

function getModuleSampleCount(mod: ModuleDetails | undefined): number | null {
  if (!mod) return null;
  const evalN = mod.evaluations?.[0]?.sample_count;
  if (typeof evalN === 'number' && evalN > 0) return evalN;
  return typeof mod.dataset.record_count === 'number' ? mod.dataset.record_count : null;
}

function RocSparkline({ rocAuc }: { rocAuc: number | null }) {
  // Deterministic curve bend scaled to real AUC in [0.5, 1.0]
  const lift = rocAuc !== null ? Math.max(0.1, Math.min(1, (rocAuc - 0.5) / 0.5)) : 0.4;
  const midY = Math.round(44 - lift * 32);
  const q1Y = Math.round(46 - lift * 22);

  return (
    <svg
      aria-hidden="true"
      className="w-24 h-12 shrink-0"
      fill="none"
      viewBox="0 0 110 52"
      xmlns="http://www.w3.org/2000/svg"
    >
      <line
        x1="6"
        y1="46"
        x2="104"
        y2="6"
        stroke="var(--ad-border)"
        strokeDasharray="3 3"
        strokeWidth="1.25"
      />
      <path
        d={`M 6 46 Q 28 ${q1Y}, 54 ${midY} T 104 6`}
        stroke="var(--ad-primary)"
        strokeLinecap="round"
        strokeWidth="2.5"
      />
      <circle cx="54" cy={midY} r="3" fill="var(--ad-primary)" />
    </svg>
  );
}

export function HomePage({
  modules,
  onNavigate,
  onOpenAbout,
}: {
  modules: ModuleDetails[];
  onNavigate: (route: RouteKey) => void;
  onOpenAbout?: (domainKey: DomainKey) => void;
}) {
  const availableCount = modules.filter((m) => m.is_available).length;
  const cardioMod = modules.find((m) => m.domain_key === 'cardiovascular');
  const diabetesMod = modules.find((m) => m.domain_key === 'diabetes');
  const lifestyleMod = modules.find((m) => m.domain_key === 'lifestyle');

  const openAbout = (domainKey: DomainKey) => {
    if (onOpenAbout) {
      onOpenAbout(domainKey);
    } else {
      onNavigate('about');
    }
  };

  return (
    <div className="space-y-6">
      {/* Stitch Hero Framing Card */}
      <Card className="p-6 sm:p-8">
        <div className="space-y-5">
          <div className="space-y-2 max-w-[74ch]">
            <p
              className="text-[12px] font-semibold uppercase tracking-wider m-0"
              style={{ color: 'var(--ad-primary)' }}
            >
              Educational Health-Awareness Modules · Separate Pipelines
            </p>
            <h1 className="text-[30px] sm:text-[36px] font-bold leading-[1.15] tracking-tight m-0">
              Arogya Dristhi
            </h1>
            <p className="text-[16px] sm:text-[17px] leading-[1.6] m-0" style={{ color: 'var(--ad-muted)' }}>
              Explore separate cardiovascular, diabetes, and lifestyle health-awareness checks, review
              what each model estimates, and inspect factor explanations and study limitations.
            </p>
          </div>

          <Alert
            title="Important: this is not medical advice"
            message="These checks do not diagnose, rule out, or confirm a health condition. Calibrated probabilities and uncalibrated scores reflect study-cohort patterns—speak with a qualified clinician if you need medical care."
            variant="warning"
          />
        </div>
      </Card>

      {/* Stitch Cohort Quick Stats Analytical Ribbon */}
      <section aria-label="Module summary metrics">
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
          <div className="ad-card p-4 flex flex-col justify-between">
            <span
              className="text-[12px] font-semibold uppercase tracking-wider"
              style={{ color: 'var(--ad-muted)' }}
            >
              Released Modules
            </span>
            <span className="text-[20px] font-bold tabular-nums mt-1">
              {availableCount} of {modules.length} Active
            </span>
          </div>

          <div className="ad-card p-4 flex flex-col justify-between">
            <span
              className="text-[12px] font-semibold uppercase tracking-wider"
              style={{ color: 'var(--ad-muted)' }}
            >
              Cardiovascular
            </span>
            <span className="text-[15px] font-semibold tabular-nums mt-1">
              Cleveland UCI (N={cardioMod?.dataset.record_count?.toLocaleString() ?? '303'})
            </span>
          </div>

          <div className="ad-card p-4 flex flex-col justify-between">
            <span
              className="text-[12px] font-semibold uppercase tracking-wider"
              style={{ color: 'var(--ad-muted)' }}
            >
              Diabetes
            </span>
            <span className="text-[15px] font-semibold tabular-nums mt-1">
              CDC NHANES (n={getModuleSampleCount(diabetesMod)?.toLocaleString() ?? '6,002'})
            </span>
          </div>

          <div className="ad-card p-4 flex flex-col justify-between">
            <span
              className="text-[12px] font-semibold uppercase tracking-wider"
              style={{ color: 'var(--ad-muted)' }}
            >
              Lifestyle
            </span>
            <span className="text-[15px] font-semibold tabular-nums mt-1">
              CDC NHANES (n={getModuleSampleCount(lifestyleMod)?.toLocaleString() ?? '8,150'})
            </span>
          </div>

          <div className="col-span-2 md:col-span-3 lg:col-span-1 ad-panel-container p-4 flex flex-col justify-between">
            <span
              className="text-[12px] font-semibold uppercase tracking-wider"
              style={{ color: 'var(--ad-muted)' }}
            >
              Data Handling
            </span>
            <span className="text-[15px] font-semibold mt-1" style={{ color: 'var(--ad-primary)' }}>
              In-Session Memory Only
            </span>
          </div>
        </div>
      </section>

      {/* Stitch 3-Column Active Computational Domain Cards */}
      <section aria-labelledby="choose-topic-heading" className="space-y-4">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-2">
          <div>
            <p
              className="text-[12px] font-semibold uppercase tracking-wider m-0"
              style={{ color: 'var(--ad-muted)' }}
            >
              Independent Assessment Pipelines
            </p>
            <h2 id="choose-topic-heading" className="text-[24px] font-bold leading-[1.25] m-0 mt-0.5">
              Choose a health topic
            </h2>
          </div>
          <p className="text-[14px] m-0 max-w-[54ch]" style={{ color: 'var(--ad-muted)' }}>
            Each topic uses a separate dataset and preprocessing contract. Outputs are never
            combined into one overall health score.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch">
          {DOMAIN_ORDER.map((domainKey) => {
            const mod = modules.find((m) => m.domain_key === domainKey);
            if (!mod) return null;

            const rocAuc = getModuleRocAuc(mod);
            const sampleN = getModuleSampleCount(mod);
            const requiredCount = mod.features.filter((f) => f.required).length;
            const statusText = mod.is_available
              ? 'Active & Available'
              : domainKey === 'lifestyle'
                ? 'Research Definition — In Progress'
                : 'Temporarily Unavailable';

            return (
              <article
                key={domainKey}
                className="ad-card ad-card-interactive flex flex-col justify-between overflow-hidden"
              >
                <div className="flex flex-col">
                  {/* Top Metric & ROC Sparkline Panel */}
                  <div
                    className="p-5 border-b"
                    style={{
                      backgroundColor: 'var(--ad-surface-low)',
                      borderColor: 'var(--ad-border-subtle)',
                    }}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <span
                          className="text-[12px] font-semibold uppercase tracking-wider"
                          style={{ color: 'var(--ad-muted)' }}
                        >
                          {mod.evaluations[0]?.evaluation_stage === 'external_validation'
                            ? 'External ROC-AUC'
                            : 'Held-out ROC-AUC'}
                        </span>
                        <div className="text-[30px] font-bold font-mono-code tabular-nums leading-[1.15] mt-1" style={{ color: 'var(--ad-primary)' }}>
                          {rocAuc !== null ? rocAuc.toFixed(4) : 'In review'}
                        </div>
                      </div>
                      <RocSparkline rocAuc={rocAuc} />
                    </div>

                    <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
                      <Badge text={statusText} variant={mod.is_available ? 'success' : 'warning'} />
                      <span className="text-[12px] font-mono-code tabular-nums" style={{ color: 'var(--ad-muted)' }}>
                        {mod.evaluations[0]?.evaluation_stage !== 'external_validation' &&
                        sampleN !== null &&
                        typeof mod.dataset.record_count === 'number' &&
                        sampleN < mod.dataset.record_count
                          ? `test n = ${sampleN.toLocaleString()}`
                          : `n = ${sampleN !== null ? sampleN.toLocaleString() : 'N/A'}`}{' '}
                        · v{mod.model_version ?? '0.0.0'}
                      </span>
                    </div>
                  </div>

                  {/* Body Specification Matrix */}
                  <div className="p-5 space-y-4">
                    <div className="flex items-start gap-2.5">
                      <span className="mt-0.5 shrink-0">{getDomainIcon(domainKey)}</span>
                      <div>
                        <h3 className="text-[19px] font-semibold leading-[1.3] m-0">
                          {mod.display_name}
                        </h3>
                        <p className="text-[13px] m-0 mt-0.5" style={{ color: 'var(--ad-muted)' }}>
                          {mod.model.algorithm_name}
                        </p>
                      </div>
                    </div>

                    <div className="ad-panel-low p-3.5 space-y-2 text-[13px]">
                      <div
                        className="flex justify-between gap-3 pb-1.5 border-b"
                        style={{ borderColor: 'var(--ad-border-subtle)' }}
                      >
                        <span style={{ color: 'var(--ad-muted)' }}>Cohort</span>
                        <span className="font-medium text-right">{mod.dataset.dataset_name}</span>
                      </div>
                      <div
                        className="flex justify-between gap-3 pb-1.5 border-b"
                        style={{ borderColor: 'var(--ad-border-subtle)' }}
                      >
                        <span style={{ color: 'var(--ad-muted)' }}>Inputs</span>
                        <span className="font-mono-code tabular-nums font-medium">
                          {mod.features.length} variables ({requiredCount} req.)
                        </span>
                      </div>
                      <div
                        className="flex justify-between gap-3 pb-1.5 border-b"
                        style={{ borderColor: 'var(--ad-border-subtle)' }}
                      >
                        <span style={{ color: 'var(--ad-muted)' }}>Output Contract</span>
                        <span className="font-medium text-right">
                          {mod.model.probability_calibrated ? 'Platt-Calibrated Prob.' : 'Uncalibrated Score'}
                        </span>
                      </div>
                      <div className="flex justify-between gap-3">
                        <span style={{ color: 'var(--ad-muted)' }}>Explainability</span>
                        <span className="font-medium text-right">SHAP &amp; LIME</span>
                      </div>
                    </div>

                    <div className="space-y-1">
                      <p className="text-[14px] font-semibold m-0">What it estimates</p>
                      <p className="text-[14px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                        {mod.ui.public_target_summary || mod.target.name}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Card Action Footer */}
                <div className="px-5 pb-5 pt-1">
                  <button
                    type="button"
                    onClick={() => onNavigate(domainKey)}
                    className={`ad-btn w-full justify-between ${
                      mod.is_available ? 'ad-btn-primary' : 'ad-btn-secondary'
                    }`}
                  >
                    <span>{mod.ui.action_label || 'Open module'}</span>
                    <ArrowRight size={17} aria-hidden="true" />
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      {/* Methodological Integrity Banner */}
      <section aria-labelledby="how-to-use-heading" className="ad-card p-6 space-y-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b" style={{ borderColor: 'var(--ad-border-subtle)' }}>
          <div className="space-y-1 max-w-[66ch]">
            <p className="text-[12px] font-semibold uppercase tracking-wider m-0" style={{ color: 'var(--ad-primary)' }}>
              Model Transparency &amp; Workflow
            </p>
            <h2 id="how-to-use-heading" className="text-[22px] font-bold leading-[1.25] m-0">
              How to use these checks
            </h2>
          </div>
          <div className="flex flex-wrap gap-3">
            <div className="ad-panel-container px-3.5 py-2 flex items-center gap-2 text-[13px]">
              <ShieldCheck size={16} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
              <span className="font-medium">No personal inputs persisted</span>
            </div>
            <div className="ad-panel-container px-3.5 py-2 flex items-center gap-2 text-[13px]">
              <BarChart3 size={16} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
              <span className="font-medium">Calibrated vs. score labeled</span>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="ad-panel-low p-4 space-y-1.5">
            <h3 className="text-[16px] font-semibold m-0 flex items-center gap-2">
              <Eye size={17} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
              <span>1. Understand the topic</span>
            </h3>
            <p className="text-[14px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
              Read what each check looks at, which cohort it was trained on, and its limitations.
            </p>
          </div>

          <div className="ad-panel-low p-4 space-y-1.5">
            <h3 className="text-[16px] font-semibold m-0 flex items-center gap-2">
              <Edit3 size={17} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
              <span>2. Confirm every input</span>
            </h3>
            <p className="text-[14px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
              Enter values manually or review extracted CSV/JSON report fields before estimating.
            </p>
          </div>

          <div className="ad-panel-low p-4 space-y-1.5">
            <h3 className="text-[16px] font-semibold m-0 flex items-center gap-2">
              <BarChart3 size={17} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
              <span>3. Read factors carefully</span>
            </h3>
            <p className="text-[14px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
              SHAP and LIME outputs describe model behavior, not causal effects or clinical advice.
            </p>
          </div>
        </div>
      </section>

      {/* Open-Science Documentation Shortcuts */}
      <section aria-label="Model documentation links" className="space-y-3">
        <div className="flex items-center justify-between">
          <p className="text-[12px] font-semibold uppercase tracking-wider m-0" style={{ color: 'var(--ad-muted)' }}>
            Model Documentation &amp; Evidence Cards
          </p>
          <span className="text-[12px]" style={{ color: 'var(--ad-muted)' }}>
            Inspect split protocols, metrics &amp; subgroups
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <button
            type="button"
            onClick={() => openAbout('cardiovascular')}
            className="ad-card ad-card-interactive p-5 text-left cursor-pointer flex flex-col justify-between gap-3"
            style={{ color: 'var(--ad-text)' }}
          >
            <div className="flex items-center justify-between w-full">
              <span
                className="w-9 h-9 rounded-[8px] flex items-center justify-center"
                style={{ backgroundColor: 'var(--ad-surface-container)', color: 'var(--ad-primary)' }}
              >
                <BookOpen size={18} aria-hidden="true" />
              </span>
              <ArrowRight size={17} aria-hidden="true" style={{ color: 'var(--ad-muted)' }} />
            </div>
            <div>
              <h3 className="text-[16px] font-semibold m-0">Cardiovascular Model Card</h3>
              <p className="text-[13px] m-0 mt-1 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                Cleveland Clinic UCI (n=303) split design, uncalibrated score notice, and bootstrap CIs.
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => openAbout('diabetes')}
            className="ad-card ad-card-interactive p-5 text-left cursor-pointer flex flex-col justify-between gap-3"
            style={{ color: 'var(--ad-text)' }}
          >
            <div className="flex items-center justify-between w-full">
              <span
                className="w-9 h-9 rounded-[8px] flex items-center justify-center"
                style={{ backgroundColor: 'var(--ad-surface-container)', color: 'var(--ad-primary)' }}
              >
                <BarChart3 size={18} aria-hidden="true" />
              </span>
              <ArrowRight size={17} aria-hidden="true" style={{ color: 'var(--ad-muted)' }} />
            </div>
            <div>
              <h3 className="text-[16px] font-semibold m-0">Diabetes NHANES Calibration</h3>
              <p className="text-[13px] m-0 mt-1 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                Platt calibration (Brier 0.0919) and untouched CDC NHANES 2021–2023 external audit.
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => openAbout('lifestyle')}
            className="ad-card ad-card-interactive p-5 text-left cursor-pointer flex flex-col justify-between gap-3"
            style={{ color: 'var(--ad-text)' }}
          >
            <div className="flex items-center justify-between w-full">
              <span
                className="w-9 h-9 rounded-[8px] flex items-center justify-center"
                style={{ backgroundColor: 'var(--ad-surface-container)', color: 'var(--ad-primary)' }}
              >
                <FileCode2 size={18} aria-hidden="true" />
              </span>
              <ArrowRight size={17} aria-hidden="true" style={{ color: 'var(--ad-muted)' }} />
            </div>
            <div>
              <h3 className="text-[16px] font-semibold m-0">Lifestyle NHANES Evidence</h3>
              <p className="text-[13px] m-0 mt-1 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                Standalone HUQ010 outcome evaluation, subgroup checks, and SHA-256 provenance.
              </p>
            </div>
          </button>
        </div>
      </section>
    </div>
  );
}
