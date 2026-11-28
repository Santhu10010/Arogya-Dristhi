import React, { useEffect, useState } from 'react';
import {
  BarChart3,
  CheckCircle2,
  Clock,
  Droplets,
  Footprints,
  HeartPulse,
  ShieldAlert,
} from 'lucide-react';
import { Alert, Badge, Card, HorizontalSignedChart } from '../components/UiPrimitives';
import type { DomainKey, ModuleDetails } from '../../shared/types';

function getDomainIcon(domainKey: DomainKey) {
  switch (domainKey) {
    case 'cardiovascular':
      return <HeartPulse size={20} aria-hidden="true" />;
    case 'diabetes':
      return <Droplets size={20} aria-hidden="true" />;
    case 'lifestyle':
      return <Footprints size={20} aria-hidden="true" />;
  }
}

export function AboutPage({
  modules,
  initialDomain = 'cardiovascular',
}: {
  modules: ModuleDetails[];
  initialDomain?: DomainKey;
}) {
  const [selectedKey, setSelectedKey] = useState<DomainKey>(initialDomain);

  useEffect(() => {
    setSelectedKey(initialDomain);
  }, [initialDomain]);

  const activeModule =
    modules.find((m) => m.domain_key === selectedKey) ?? modules[0];

  if (!activeModule) {
    return (
      <Alert
        title="Model registry unavailable"
        message="No model module manifests were loaded."
        variant="error"
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Stitch Top Analytical Registry Header */}
      <Card className="p-6 sm:p-8">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
          <div className="space-y-2 max-w-[72ch]">
            <p
              className="text-[12px] font-semibold uppercase tracking-wider m-0"
              style={{ color: 'var(--ad-primary)' }}
            >
              Technical Evidence &amp; Model Registry · Optional Reading
            </p>
            <h1 className="text-[28px] sm:text-[32px] font-bold leading-[1.2] m-0 flex items-start gap-2.5">
              <BarChart3
                size={28}
                aria-hidden="true"
                className="shrink-0 mt-1"
                style={{ color: 'var(--ad-primary)' }}
              />
              <span>How these checks were developed</span>
            </h1>
            <p className="text-[15px] sm:text-[16px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
              Review each independent model&apos;s target, dataset provenance, preprocessing pipeline,
              measured holdout/external metrics, subgroup checks, and limitations.
            </p>
          </div>
          <div className="ad-panel-low px-4 py-2.5 text-[13px] font-mono-code shrink-0">
            {modules.filter((m) => m.is_available).length} of {modules.length} Active Models
          </div>
        </div>
      </Card>

      {/* Stitch Interactive 3-Card Domain Registry Selector */}
      <div
        role="tablist"
        aria-label="Select a model domain"
        className="grid grid-cols-1 md:grid-cols-3 gap-3 p-1.5 rounded-[12px] border"
        style={{
          backgroundColor: 'var(--ad-surface-high)',
          borderColor: 'var(--ad-border)',
        }}
      >
        {modules.map((mod) => {
          const active = mod.domain_key === activeModule.domain_key;
          const n = mod.evaluations[0]?.sample_count ?? mod.dataset.record_count ?? 'N/A';
          return (
            <button
              key={mod.domain_key}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setSelectedKey(mod.domain_key)}
              className="flex items-center justify-between gap-3 p-3.5 rounded-[10px] border cursor-pointer text-left transition-colors"
              style={{
                backgroundColor: active ? 'var(--ad-surface)' : 'transparent',
                borderColor: active ? 'var(--ad-primary)' : 'transparent',
                color: active ? 'var(--ad-text)' : 'var(--ad-muted)',
                boxShadow: active ? 'var(--ad-shadow-1)' : 'none',
              }}
            >
              <div className="flex items-center gap-3 min-w-0">
                <span
                  className="w-9 h-9 rounded-[8px] flex items-center justify-center shrink-0"
                  style={{
                    backgroundColor: active ? 'var(--ad-info-bg)' : 'var(--ad-surface-container)',
                    color: active ? 'var(--ad-primary)' : 'var(--ad-muted)',
                  }}
                >
                  {getDomainIcon(mod.domain_key)}
                </span>
                <div className="min-w-0">
                  <div className="text-[14px] font-semibold truncate" style={{ color: 'var(--ad-text)' }}>
                    {mod.display_name}
                  </div>
                  <div className="text-[12px] font-mono-code truncate" style={{ color: 'var(--ad-muted)' }}>
                    {mod.dataset.dataset_name} (n={typeof n === 'number' ? n.toLocaleString() : n})
                  </div>
                </div>
              </div>
              <span
                className="text-[12px] font-mono-code font-semibold shrink-0"
                style={{ color: active ? 'var(--ad-primary)' : 'var(--ad-muted)' }}
              >
                {mod.checklist_completion.toFixed(0)}%
              </span>
            </button>
          );
        })}
      </div>

      <ModuleEvidenceView module={activeModule} />
    </div>
  );
}

function ModuleEvidenceView({ module }: { module: ModuleDetails }) {
  const isLifestyleGated = module.domain_key === 'lifestyle' && !module.is_available;
  const isDiabetesLearning = module.domain_key === 'diabetes' && !module.is_available;

  const badgeText = isLifestyleGated
    ? 'Lifestyle Learning Module — In Progress'
    : isDiabetesLearning
      ? 'Diabetes Patterns Learning Module — In Review'
      : module.is_available
        ? 'Available for health-awareness learning'
        : 'Temporarily unavailable';

  const badgeVariant = !module.is_available ? 'warning' : 'success';

  const evalItem = module.evaluations[0];
  const additionalEvaluations = module.evaluations.slice(1).filter(
    (evaluation) => evaluation.evaluation_stage === 'external_test' || evaluation.evaluation_stage === 'temporal_test',
  );
  const legacyFormula = evalItem?.metrics_status === 'source_reported_not_independently_reproduced';
  const metricValues: Record<string, number> = {};
  if (evalItem?.metrics) {
    for (const m of evalItem.metrics) {
      metricValues[m.metric_key] = m.metric_value;
    }
  } else if (evalItem) {
    for (const k of ['accuracy', 'precision', 'recall', 'specificity', 'f1', 'roc_auc', 'brier_score'] as const) {
      if (typeof evalItem[k] === 'number') {
        metricValues[k] = evalItem[k] as number;
      }
    }
  }

  const displayOrder = ['accuracy', 'precision', 'recall', 'specificity', 'f1', 'roc_auc'] as const;
  const chartRows = displayOrder
    .filter((k) => typeof metricValues[k] === 'number')
    .map((k) => ({
      label: k.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
      value: metricValues[k],
      displayValue: metricValues[k].toFixed(4),
    }));

  const ext = module.extended_evaluation;
  const cm = ext?.confusion_matrix ?? evalItem?.confusion_matrix;

  // Compute proportional split visualizer widths if numeric
  const trainN = typeof ext?.train_samples === 'number' ? ext.train_samples : 0;
  const valN = typeof ext?.val_samples === 'number' ? ext.val_samples : 0;
  const testN = typeof ext?.test_samples === 'number' ? ext.test_samples : 0;
  const splitTotal = trainN + valN + testN;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="text-[24px] font-bold leading-[1.25] m-0">{module.display_name}</h2>
          <Badge text={badgeText} variant={badgeVariant} />
        </div>
        <p className="text-[14px] font-mono-code font-semibold m-0 tabular-nums">
          Evidence checklist: {module.checklist_completion.toFixed(1)}% complete
        </p>
      </div>

      {module.is_available ? (
        <Alert
          title="Use this information carefully"
          message="This check is for health-awareness learning. It cannot diagnose, rule out, or confirm a health condition."
          variant="success"
        />
      ) : (
        <Alert
          title="This check is unavailable for personal predictions"
          message={
            isLifestyleGated
              ? module.ui.unavailable_message || 'The Lifestyle model is temporarily unavailable.'
              : isDiabetesLearning
                ? 'The diabetes-patterns learning module is in review and intentionally has no personal-score workflow.'
                : module.ui.unavailable_message || 'This check is temporarily unavailable.'
          }
          variant="warning"
        />
      )}

      {/* Checklist summary */}
      <Card>
        <h3 className="text-[18px] font-semibold m-0 mb-3">Evidence gate &amp; release checklist</h3>
        <p className="text-[13px] m-0 mb-3 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
          {Object.values(module.evidence_checklist).filter(Boolean).length} of {Object.keys(module.evidence_checklist).length} checks completed for the active version.
          {legacyFormula && ' The available Lifestyle formula has a separate demonstration approval. Training and evaluation evidence is still outstanding for that formula.'}
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 text-[14px]">
          {Object.entries(module.evidence_checklist).map(([key, done]) => (
            <div key={key} className="ad-panel-low px-3 py-2 flex items-center gap-2">
              {done ? (
                <CheckCircle2 size={16} aria-hidden="true" style={{ color: 'var(--ad-success)' }} />
              ) : (
                <Clock size={16} aria-hidden="true" style={{ color: 'var(--ad-warning)' }} />
              )}
              <span>{key === 'external_evaluation_completed' ? 'independent external evaluation completed' : key.replace(/_/g, ' ')}</span>
              <span className="sr-only">{done ? 'Complete' : 'Pending evidence'}</span>
            </div>
          ))}
        </div>
        {module.review_rationale && (
          <p
            className="text-[14px] mt-3 mb-0 pt-3 border-t"
            style={{ borderColor: 'var(--ad-border-subtle)', color: 'var(--ad-muted)' }}
          >
            <strong style={{ color: 'var(--ad-text)' }}>Release review note:</strong> {module.review_rationale}
          </p>
        )}
      </Card>

      {/* Stitch 12-Column Evidence Grid: 8 Cols Primary Specs + 4 Cols Visuals & Meta */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        <div className="xl:col-span-8 space-y-6">
          <Card status={module.evidence_checklist.target_defined ? 'success' : 'warning'}>
            <p className="text-[11px] font-mono-code uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
              Section 01 · Formal Construct
            </p>
            <h3 className="text-[19px] font-semibold m-0 mb-3">Intended Use and Target</h3>
            <dl className="space-y-3 m-0 text-[15px]">
              <div className="ad-panel-low p-3">
                <dt className="font-semibold text-[13px] mb-0.5" style={{ color: 'var(--ad-primary)' }}>Target</dt>
                <dd className="m-0">{module.target.name}</dd>
              </div>
              <div>
                <dt className="font-semibold text-[14px]">Target Definition</dt>
                <dd className="m-0" style={{ color: 'var(--ad-muted)' }}>{module.target.definition}</dd>
              </div>
              <div>
                <dt className="font-semibold text-[14px]">Positive Class Meaning</dt>
                <dd className="m-0" style={{ color: 'var(--ad-muted)' }}>{module.target.positive_class}</dd>
              </div>
              <div>
                <dt className="font-semibold text-[14px]">Intended Use</dt>
                <dd className="m-0" style={{ color: 'var(--ad-muted)' }}>{module.target.intended_use}</dd>
              </div>
            </dl>
          </Card>

          <Card status={module.evidence_checklist.dataset_provenance_documented ? 'success' : 'warning'}>
            <p className="text-[11px] font-mono-code uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
              Section 02 · Cohort Provenance
            </p>
            <h3 className="text-[19px] font-semibold m-0 mb-3">Dataset Provenance and Eligible Population</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-4">
              <div className="ad-panel-low p-3">
                <div className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--ad-muted)' }}>Source</div>
                <div className="text-[13px] font-semibold mt-0.5">{module.dataset.source_name}</div>
              </div>
              <div className="ad-panel-low p-3">
                <div className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--ad-muted)' }}>Cohort Size</div>
                <div className="text-[14px] font-bold font-mono-code tabular-nums mt-0.5">
                  {module.dataset.record_count?.toLocaleString() ?? 'N/A'}
                </div>
              </div>
              <div className="ad-panel-low p-3">
                <div className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--ad-muted)' }}>Features</div>
                <div className="text-[14px] font-bold font-mono-code tabular-nums mt-0.5">
                  {module.features.length}
                </div>
              </div>
              <div className="ad-panel-low p-3">
                <div className="text-[11px] uppercase tracking-wider" style={{ color: 'var(--ad-muted)' }}>Version</div>
                <div className="text-[13px] font-semibold mt-0.5">{module.dataset.dataset_version}</div>
              </div>
            </div>

            <dl className="space-y-3 m-0 text-[15px]">
              <div>
                <dt className="font-semibold text-[14px]">Eligible Population</dt>
                <dd className="m-0" style={{ color: 'var(--ad-muted)' }}>{module.target.eligible_population}</dd>
              </div>
              {module.target.population_notes && (
                <div>
                  <dt className="font-semibold text-[14px]" style={{ color: 'var(--ad-warning)' }}>Population Notice</dt>
                  <dd className="m-0 text-[14px]" style={{ color: 'var(--ad-warning)' }}>
                    {module.target.population_notes}
                  </dd>
                </div>
              )}
              <div>
                <dt className="font-semibold text-[14px]">Cohort Description</dt>
                <dd className="m-0" style={{ color: 'var(--ad-muted)' }}>{module.dataset.cohort_description}</dd>
              </div>
              <div>
                <dt className="font-semibold text-[14px]">License and Access</dt>
                <dd className="m-0 text-[14px]" style={{ color: 'var(--ad-muted)' }}>
                  {module.dataset.license_name}
                  {module.dataset.access_notes ? ` — ${module.dataset.access_notes}` : ''}
                </dd>
              </div>
            </dl>
          </Card>

          <Card status={module.evidence_checklist.feature_schema_frozen ? 'success' : 'warning'}>
            <p className="text-[11px] font-mono-code uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
              Section 03 · Feature Schema
            </p>
            <h3 className="text-[19px] font-semibold m-0 mb-2">Features and Preprocessing</h3>
            <p className="text-[14px] m-0 mb-2">
              This module defines {module.features.length} features (
              {module.features.filter((f) => f.required).length} required,{' '}
              {module.features.filter((f) => !f.required).length} optional) under schema version{' '}
              <code className="font-mono-code">{module.schema_version}</code>.
            </p>
            <p className="text-[14px] m-0 mb-4" style={{ color: 'var(--ad-muted)' }}>
              <strong style={{ color: 'var(--ad-text)' }}>Preprocessing summary:</strong> {module.model.preprocessing_summary}
            </p>
            <div className="overflow-x-auto rounded-[10px] border" style={{ borderColor: 'var(--ad-border)' }}>
              <table className="w-full text-left border-collapse text-[13px]">
                <thead>
                  <tr style={{ backgroundColor: 'var(--ad-surface-container)', borderBottom: '1px solid var(--ad-border)' }}>
                    <th className="py-2 px-3 font-semibold">Feature</th>
                    <th className="py-2 px-3 font-semibold">Type</th>
                    <th className="py-2 px-3 font-semibold">Unit / Range</th>
                  </tr>
                </thead>
                <tbody>
                  {module.features.map((f) => (
                    <tr
                      key={f.feature_key}
                      style={{ borderBottom: '1px solid var(--ad-border-subtle)' }}
                    >
                      <td className="py-2 px-3 font-medium">{f.display_label}</td>
                      <td className="py-2 px-3 font-mono-code">{f.data_type}</td>
                      <td className="py-2 px-3" style={{ color: 'var(--ad-muted)' }}>
                        {f.unit || '—'}
                        {f.minimum_value !== null && f.maximum_value !== null
                          ? ` (${f.minimum_value}–${f.maximum_value})`
                          : ''}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card status={module.evidence_checklist.split_protocol_documented ? 'success' : 'warning'}>
            <p className="text-[11px] font-mono-code uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
              Section 04 · Leakage-Safe Partitioning
            </p>
            <h3 className="text-[19px] font-semibold m-0 mb-2">Train / Validation / Test Design</h3>
            <p className="text-[14px] m-0 mb-3 leading-relaxed">
              {ext?.split_protocol ||
                evalItem?.split_description ||
                'No verified split protocol is registered for this version.'}
            </p>
            {ext && (
              <div className="space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-[13px]">
                  <div className="ad-panel-low p-3">
                    <div style={{ color: 'var(--ad-muted)' }}>Training set</div>
                    <div className="font-semibold font-mono-code mt-0.5">{ext.train_samples}</div>
                  </div>
                  <div className="ad-panel-low p-3">
                    <div style={{ color: 'var(--ad-muted)' }}>Validation / Calibration</div>
                    <div className="font-semibold font-mono-code mt-0.5">{ext.val_samples}</div>
                  </div>
                  <div className="ad-panel-low p-3">
                    <div style={{ color: 'var(--ad-muted)' }}>Test / External Evaluation</div>
                    <div className="font-semibold font-mono-code mt-0.5">{ext.test_samples}</div>
                  </div>
                </div>
                {splitTotal > 0 && (
                  <div className="h-2.5 w-full rounded-full overflow-hidden flex" style={{ backgroundColor: 'var(--ad-surface-container)' }}>
                    <div style={{ width: `${(trainN / splitTotal) * 100}%`, backgroundColor: 'var(--ad-primary)' }} />
                    <div style={{ width: `${(valN / splitTotal) * 100}%`, backgroundColor: 'var(--ad-primary-hover)' }} />
                    <div style={{ width: `${(testN / splitTotal) * 100}%`, backgroundColor: 'var(--ad-secondary)' }} />
                  </div>
                )}
              </div>
            )}
          </Card>

          <Card status={module.evidence_checklist.metrics_reported ? 'success' : 'warning'}>
            <p className="text-[11px] font-mono-code uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
              Section 05 · Empirical Verification
            </p>
            <h3 className="text-[19px] font-semibold m-0 mb-3">
              {legacyFormula ? 'Legacy Formula & Source-Reported Metrics' : 'Selected Model & Measured Metrics'}
            </h3>
            {evalItem?.metrics_notes && (
              <p className="text-[13px] m-0 mb-3 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                {evalItem.metrics_notes}
              </p>
            )}
            <div className="ad-panel-low p-3.5 mb-4 grid grid-cols-1 sm:grid-cols-3 gap-3 text-[13px]">
              <div>
                <div style={{ color: 'var(--ad-muted)' }}>Algorithm</div>
                <div className="font-semibold mt-0.5">{module.model.algorithm_name}</div>
              </div>
              <div>
                <div style={{ color: 'var(--ad-muted)' }}>Output Type</div>
                <div className="font-semibold mt-0.5">
                  {module.model.output_kind} ({module.model.probability_calibrated ? 'calibrated' : 'uncalibrated'})
                </div>
              </div>
              <div>
                <div style={{ color: 'var(--ad-muted)' }}>Decision Threshold</div>
                <div className="font-semibold font-mono-code tabular-nums mt-0.5">
                  {module.model.threshold_value !== null ? module.model.threshold_value : 'Not set'}
                </div>
              </div>
            </div>

            {cm && (
              <p className="text-[13px] font-mono-code m-0 mb-3" style={{ color: 'var(--ad-muted)' }}>
                <strong>Confusion Matrix:</strong> TN={cm.tn} | FP={cm.fp} | FN={cm.fn} | TP={cm.tp}
              </p>
            )}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-4">
              {Object.entries(metricValues).map(([k, v]) => (
                <div key={k} className="ad-panel-low p-3">
                  <div className="text-[12px] font-semibold uppercase" style={{ color: 'var(--ad-muted)' }}>
                    {k.replace(/_/g, ' ')}
                  </div>
                  <div className="text-[19px] font-bold font-mono-code tabular-nums mt-0.5">
                    {v.toFixed(4)}
                  </div>
                </div>
              ))}
            </div>
            {ext?.confidence_intervals && ext.confidence_intervals.length > 0 && (
              <div>
                <h4 className="text-[14px] font-semibold m-0 mb-2">
                  Bootstrap Confidence Intervals (95%)
                </h4>
                <div className="overflow-x-auto rounded-[8px] border" style={{ borderColor: 'var(--ad-border)' }}>
                  <table className="w-full text-left border-collapse text-[13px]">
                    <thead>
                      <tr style={{ backgroundColor: 'var(--ad-surface-container)', borderBottom: '1px solid var(--ad-border)' }}>
                        <th className="py-1.5 px-3 font-semibold">Metric</th>
                        <th className="py-1.5 px-3 font-semibold text-right">Point Estimate</th>
                        <th className="py-1.5 px-3 font-semibold text-right">95% CI</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ext.confidence_intervals.map((ci) => (
                        <tr key={ci.label} style={{ borderBottom: '1px solid var(--ad-border-subtle)' }}>
                          <td className="py-1.5 px-3 font-medium">{ci.label}</td>
                          <td className="py-1.5 px-3 text-right font-mono-code tabular-nums">{ci.value}</td>
                          <td className="py-1.5 px-3 text-right font-mono-code tabular-nums" style={{ color: 'var(--ad-muted)' }}>
                            {ci.ci}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </Card>

          <Card status={ext?.subgroups?.length ? 'success' : 'warning'}>
            <p className="text-[11px] font-mono-code uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
              Section 06 · Demographic Audit
            </p>
            <h3 className="text-[19px] font-semibold m-0 mb-3">Subgroup Evidence</h3>
            {ext?.subgroups && ext.subgroups.length > 0 ? (
              <div className="overflow-x-auto rounded-[10px] border" style={{ borderColor: 'var(--ad-border)' }}>
                <table className="w-full text-left border-collapse text-[13px]">
                  <thead>
                    <tr style={{ backgroundColor: 'var(--ad-surface-container)', borderBottom: '1px solid var(--ad-border)' }}>
                      <th className="py-2 px-3 font-semibold">Subgroup</th>
                      <th className="py-2 px-3 font-semibold text-right">Sample n</th>
                      <th className="py-2 px-3 font-semibold text-right">Accuracy</th>
                      <th className="py-2 px-3 font-semibold text-right">ROC-AUC</th>
                      <th className="py-2 px-3 font-semibold text-right">Recall</th>
                    </tr>
                  </thead>
                  <tbody>
                    {ext.subgroups.map((sg) => (
                      <tr key={sg.label} style={{ borderBottom: '1px solid var(--ad-border-subtle)' }}>
                        <td className="py-2 px-3 font-medium">
                          {sg.label}
                          {sg.notes && (
                            <div className="text-[12px] font-normal" style={{ color: 'var(--ad-muted)' }}>
                              {sg.notes}
                            </div>
                          )}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-code tabular-nums">
                          {sg.sample_count ?? '—'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-code tabular-nums">
                          {sg.accuracy !== undefined ? sg.accuracy.toFixed(4) : '—'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-code tabular-nums">
                          {sg.roc_auc !== undefined ? sg.roc_auc.toFixed(2) : '—'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-code tabular-nums">
                          {sg.recall !== undefined ? sg.recall.toFixed(2) : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-[14px] m-0" style={{ color: 'var(--ad-muted)' }}>
                Not evaluated or unavailable for this module.
              </p>
            )}
          </Card>

          <Card status={module.evidence_checklist.limitations_documented ? 'success' : 'warning'}>
            <h3 className="text-[19px] font-semibold m-0 mb-3 flex items-center gap-2">
              <ShieldAlert size={19} aria-hidden="true" style={{ color: 'var(--ad-warning)' }} />
              <span>Known Limitations &amp; Non-Diagnostic Boundaries</span>
            </h3>
            <ul className="m-0 pl-5 space-y-2 text-[14px] leading-relaxed">
              {module.limitations.map((lim, idx) => (
                <li key={idx}>{lim}</li>
              ))}
            </ul>
          </Card>
        </div>

        {/* Right: Analysis & Provenance Rail (4 Cols) */}
        <div className="xl:col-span-4 space-y-6">
          <Card status={chartRows.length > 0 && !legacyFormula ? 'success' : 'warning'}>
            <h3 className="text-[18px] font-semibold m-0 mb-1.5">Performance Graph</h3>
            {chartRows.length > 0 ? (
              <>
                <p className="text-[13px] m-0 mb-4" style={{ color: 'var(--ad-muted)' }}>
                  {evalItem?.evaluation_label || 'Registered evaluation'}
                </p>
                <HorizontalSignedChart
                  title="Documented evaluation metrics"
                  rows={chartRows}
                  xAxisLabel="Scores range from 0 to 1. Cohort metrics only; not a comparison across domains."
                />
              </>
            ) : (
              <p className="text-[14px] m-0" style={{ color: 'var(--ad-muted)' }}>
                No plottable evaluation metrics registered.
              </p>
            )}
          </Card>

          {ext?.global_importance && (
            <Card status="success">
              <h3 className="text-[18px] font-semibold m-0 mb-1.5">Global Feature Importance</h3>
              <p className="text-[13px] m-0 mb-4" style={{ color: 'var(--ad-muted)' }}>
                {ext.global_importance.method_label}
              </p>
              <HorizontalSignedChart
                title="Global feature importance"
                rows={ext.global_importance.items.map((item) => ({
                  label: item.display_label,
                  value: item.importance,
                  displayValue: item.importance.toFixed(3),
                }))}
                xAxisLabel="Relative standardized weight share across the training cohort; not causal."
              />
            </Card>
          )}

          {additionalEvaluations.map((evaluation) => (
            <Card key={evaluation.evaluation_label ?? evaluation.evaluation_stage}>
              <h3 className="text-[18px] font-semibold m-0 mb-2">{evaluation.evaluation_label}</h3>
              <p className="text-[14px] m-0 mb-2 leading-relaxed">
                {evaluation.sample_count?.toLocaleString()} eligible survey responses.
              </p>
              <dl className="grid grid-cols-2 gap-2 text-[14px] m-0 mb-3">
                {[
                  ['roc_auc', 'ROC-AUC'],
                  ['recall', 'Recall at the fixed cutoff'],
                  ['specificity', 'Specificity'],
                  ['brier_score', 'Brier score'],
                ].map(([key, label]) => {
                  const value = evaluation.metrics?.find((metric) => metric.metric_key === key)?.metric_value;
                  return (
                    <div key={key}>
                      <dt>{label}</dt>
                      <dd className="m-0 font-semibold">{value?.toFixed(3) ?? 'Not reported'}</dd>
                    </div>
                  );
                })}
              </dl>
              <p className="text-[13px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                {evaluation.metrics_notes}
              </p>
            </Card>
          ))}

          <Card status={module.model.probability_calibrated ? 'success' : 'warning'}>
            <h3 className="text-[18px] font-semibold m-0 mb-2">Calibration and Uncertainty</h3>
            <p className="text-[14px] m-0 mb-2 leading-relaxed">
              This model outputs a <strong>{module.model.output_kind}</strong>,{' '}
              {module.model.probability_calibrated
                ? 'with documented probability calibration.'
                : 'not a calibrated probability.'}
            </p>
            {module.model.calibration_summary && (
              <p className="text-[13px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                {module.model.calibration_summary}
              </p>
            )}
          </Card>

          <Card status="success">
            <h3 className="text-[18px] font-semibold m-0 mb-2">Explanation Method</h3>
            <p className="text-[14px] m-0 mb-2 leading-relaxed">
              {legacyFormula ? (
                <>The fixed formula provides <strong>analytic input contributions</strong>. A trained-model SHAP or LIME explanation is unavailable for this version.</>
              ) : (
                <>Primary method: <strong>SHAP</strong> (SHapley Additive exPlanations) for compatible
                tabular models, with secondary <strong>LIME</strong> local surrogate comparison.</>
              )}
            </p>
            <p className="text-[13px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
              Explanations describe which inputs influenced this model&apos;s output; they do not
              establish causality or clinical reasoning.
            </p>
          </Card>

          <Card status={module.model_version ? 'success' : 'warning'}>
            <h3 className="text-[18px] font-semibold m-0 mb-3">Reproduction Information</h3>
            <dl className="space-y-2.5 m-0 text-[13px]">
              <div className="ad-panel-low p-2.5">
                <dt className="font-semibold">Model Version</dt>
                <dd className="m-0 font-mono-code mt-0.5">{module.model_version || 'Pending'}</dd>
              </div>
              <div className="ad-panel-low p-2.5">
                <dt className="font-semibold">Artifact URI</dt>
                <dd className="m-0 font-mono-code break-all mt-0.5">
                  {module.model.artifact_uri || 'Pending'}
                </dd>
              </div>
              <div className="ad-panel-low p-2.5">
                <dt className="font-semibold">SHA-256</dt>
                <dd className="m-0 font-mono-code break-all mt-0.5">
                  {module.model.artifact_sha256 || 'Pending'}
                </dd>
              </div>
              <div className="ad-panel-low p-2.5">
                <dt className="font-semibold">Schema Version</dt>
                <dd className="m-0 font-mono-code mt-0.5">{module.schema_version}</dd>
              </div>
            </dl>
          </Card>
        </div>
      </div>
    </div>
  );
}
