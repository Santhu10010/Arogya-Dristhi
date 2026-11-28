import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Droplets,
  Edit3,
  FileSpreadsheet,
  FileText,
  Footprints,
  HeartPulse,
  RotateCcw,
  ShieldCheck,
  Upload,
} from 'lucide-react';
import { extractReport, runPredictionRequest } from '../api';
import { Alert, Badge, Card, HorizontalSignedChart } from './UiPrimitives';
import demoInputs from '../../../config/demo_inputs.json';
import type { DomainKey, FeatureDefinition, ModuleDetails, PredictionResult } from '../../shared/types';
import type { RouteKey } from './Shell';

type WorkflowStep = 'form' | 'review' | 'result';
type InputMode = 'manual' | 'report';

function formatInputLabel(feature: FeatureDefinition): string {
  const unit = feature.unit ? ` (${feature.unit})` : '';
  const req = feature.required ? ' *' : '';
  return `${feature.display_label}${unit}${req}`;
}

function formatInputHelp(feature: FeatureDefinition): string {
  const parts = [feature.description];
  if (feature.minimum_value !== null && feature.maximum_value !== null) {
    const unit = feature.unit ? ` ${feature.unit}` : '';
    parts.push(`Accepted range: ${feature.minimum_value} to ${feature.maximum_value}${unit}.`);
  }
  return parts.filter(Boolean).join(' ').trim();
}

function getPredictionOutputDisplay(
  output: PredictionResult['output'],
  _module: ModuleDetails,
): {
  label: string;
  displayValue: string;
  note: string;
} {
  const val = Number(output.value);
  if (val >= 0 && val <= 1) {
    return {
      label: 'Experimental academic-demo model score',
      displayValue: `${(val * 100).toFixed(1)}%`,
      note: 'Scaled from the model output for demonstration. This is not a probability, diagnosis, future-risk estimate, or medical recommendation.',
    };
  }
  return {
    label: 'Experimental academic-demo model score',
    displayValue: val.toFixed(4),
    note: 'This is not a probability, diagnosis, future-risk estimate, or medical recommendation.',
  };
}

function validateFeatureValues(
  features: FeatureDefinition[],
  rawValues: Record<string, string>,
): { parsed: Record<string, number>; errors: Record<string, string> } {
  const parsed: Record<string, number> = {};
  const errors: Record<string, string> = {};

  for (const feat of features) {
    const raw = (rawValues[feat.feature_key] ?? '').trim();
    if (feat.required && raw === '') {
      errors[feat.feature_key] = `${feat.display_label} is required.`;
      continue;
    }
    if (raw === '') continue;

    const num = Number(raw);
    if (!Number.isFinite(num)) {
      errors[feat.feature_key] = `${feat.display_label} must be a valid number.`;
      continue;
    }
    if (feat.data_type === 'integer' && !Number.isInteger(num)) {
      errors[feat.feature_key] = `${feat.display_label} must be a whole number.`;
      continue;
    }
    if (feat.data_type === 'category') {
      const allowed = feat.allowed_values.map((v) => Number(v));
      if (allowed.length > 0 && !allowed.includes(num)) {
        errors[feat.feature_key] = `${feat.display_label} must be one of the supported options.`;
        continue;
      }
    }
    if (feat.minimum_value !== null && num < feat.minimum_value) {
      errors[feat.feature_key] = `${feat.display_label} must be at least ${feat.minimum_value}.`;
      continue;
    }
    if (feat.maximum_value !== null && num > feat.maximum_value) {
      errors[feat.feature_key] = `${feat.display_label} must be at most ${feat.maximum_value}.`;
      continue;
    }
    parsed[feat.feature_key] = num;
  }

  return { parsed, errors };
}

export function DomainAssessmentWorkflow({
  module,
  icon,
  categoryLabels,
  nonDiagnosticTitle,
  nonDiagnosticMessage,
  snapshotSubtitle,
  onNavigate,
  onOpenAbout,
}: {
  module: ModuleDetails;
  icon: React.ReactNode;
  categoryLabels: Record<string, Record<number, string>>;
  nonDiagnosticTitle: string;
  nonDiagnosticMessage: string;
  snapshotSubtitle: string;
  onNavigate: (route: RouteKey) => void;
  onOpenAbout: () => void;
}) {
  const sortedFeatures = useMemo(
    () =>
      [...module.features].sort(
        (a, b) => a.display_order - b.display_order || a.feature_key.localeCompare(b.feature_key),
      ),
    [module.features],
  );

  const getCategoryLabel = (featureKey: string, value: unknown): string => {
    const num = Number(value);
    const map = categoryLabels[featureKey];
    if (map && Number.isFinite(num) && num in map) {
      return map[num];
    }
    return value === undefined || value === null || value === '' ? '—' : String(value);
  };

  const [step, setStep] = useState<WorkflowStep>('form');
  const [inputMode, setInputMode] = useState<InputMode>('manual');

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, [step]);

  const [formStrings, setFormStrings] = useState<Record<string, string>>({});
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [confirmedInputs, setConfirmedInputs] = useState<Record<string, number>>({});

  // Report upload state
  const [reportFileName, setReportFileName] = useState<string | null>(null);
  const [reportParsing, setReportParsing] = useState(false);
  const [reportErrors, setReportErrors] = useState<string[]>([]);
  const [candidateStrings, setCandidateStrings] = useState<Record<string, string> | null>(null);
  const [reportConfirmedChecked, setReportConfirmedChecked] = useState(false);
  const [demoAcknowledged, setDemoAcknowledged] = useState(false);
  const [isDraggingFile, setIsDraggingFile] = useState(false);

  // Prediction state
  const [predicting, setPredicting] = useState(false);
  const [predictError, setPredictError] = useState<string | null>(null);
  const [result, setResult] = useState<PredictionResult | null>(null);

  // Expandable result details
  const [showUsedValues, setShowUsedValues] = useState(false);
  const [showExactContribs, setShowExactContribs] = useState(false);
  const [showLimeDetails, setShowLimeDetails] = useState(false);

  const featureLabelMap = useMemo(() => {
    const map = new Map<string, FeatureDefinition>();
    for (const f of sortedFeatures) {
      map.set(f.feature_key, f);
    }
    return map;
  }, [sortedFeatures]);

  const handleManualSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const { parsed, errors } = validateFeatureValues(sortedFeatures, formStrings);
    setFieldErrors(errors);
    if (Object.keys(errors).length === 0) {
      setConfirmedInputs(parsed);
      setPredictError(null);
      setStep('review');
    }
  };

  const loadDemoInputs = (preset: Record<string, number>) => {
    setFormStrings(Object.fromEntries(Object.entries(preset).map(([key, value]) => [key, String(value)])));
    setFieldErrors({});
    setConfirmedInputs({});
    setDemoAcknowledged(false);
    setPredictError(null);
  };

  const processUploadedFile = async (file: File) => {
    setReportFileName(file.name);
    setReportErrors([]);
    setCandidateStrings(null);
    setReportConfirmedChecked(false);
    setReportParsing(true);
    try {
      const content = await file.text();
      const extracted = await extractReport(module.domain_key, file.name, content);
      if (extracted.errors && extracted.errors.length > 0) {
        setReportErrors(extracted.errors);
      }
      const keys = Object.keys(extracted.candidates || {});
      if (keys.length > 0) {
        const next: Record<string, string> = {};
        for (const f of sortedFeatures) {
          const val = extracted.candidates[f.feature_key];
          next[f.feature_key] = val !== undefined && val !== null ? String(val) : '';
        }
        setCandidateStrings(next);
      } else if (!extracted.errors || extracted.errors.length === 0) {
        setReportErrors([
          `No supported ${module.display_name.toLowerCase()} feature keys were found in the uploaded file.`,
        ]);
      }
    } catch (err) {
      setReportErrors([err instanceof Error ? err.message : 'Report extraction failed.']);
    } finally {
      setReportParsing(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    await processUploadedFile(file);
    e.target.value = '';
  };

  const handleDropFile = async (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDraggingFile(false);
    if (reportParsing) return;
    const file = e.dataTransfer.files?.[0];
    if (file) {
      await processUploadedFile(file);
    }
  };

  const handleConfirmReportSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!candidateStrings) return;
    if (!reportConfirmedChecked) {
      setReportErrors(['You must explicitly confirm the extracted values before proceeding.']);
      return;
    }
    const { parsed, errors } = validateFeatureValues(sortedFeatures, candidateStrings);
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) {
      setReportErrors(Object.values(errors));
      return;
    }
    setReportErrors([]);
    setFormStrings(candidateStrings);
    setConfirmedInputs(parsed);
    setPredictError(null);
    setStep('review');
  };

  const handleRunPrediction = async () => {
    if (!demoAcknowledged) {
      setPredictError('Acknowledge the experimental academic-demo notice before viewing a model score.');
      return;
    }
    setPredicting(true);
    setPredictError(null);
    try {
      const res = await runPredictionRequest(module.domain_key, confirmedInputs);
      setResult(res);
      setStep('result');
    } catch (err) {
      setPredictError(err instanceof Error ? err.message : 'Prediction failed.');
    } finally {
      setPredicting(false);
    }
  };

  const handleReset = () => {
    setFormStrings({});
    setFieldErrors({});
    setConfirmedInputs({});
    setCandidateStrings(null);
    setReportFileName(null);
    setReportErrors([]);
    setReportConfirmedChecked(false);
    setDemoAcknowledged(false);
    setPredictError(null);
    setResult(null);
    setShowUsedValues(false);
    setShowExactContribs(false);
    setShowLimeDetails(false);
    setStep('form');
  };

  const evalSnapshot = module.evaluations[0];
  const evalMetricsMap = useMemo(() => {
    const map: Record<string, number> = {};
    if (evalSnapshot?.metrics) {
      for (const m of evalSnapshot.metrics) {
        map[m.metric_key] = m.metric_value;
      }
    }
    return map;
  }, [evalSnapshot]);

  const stepIndex = step === 'form' ? 1 : step === 'review' ? 2 : 3;

  const domainSwitchItems: Array<{ key: DomainKey; label: string; icon: React.ReactNode }> = [
    { key: 'cardiovascular', label: 'Cardiovascular', icon: <HeartPulse size={15} aria-hidden="true" /> },
    { key: 'diabetes', label: 'Diabetes', icon: <Droplets size={15} aria-hidden="true" /> },
    { key: 'lifestyle', label: 'Lifestyle', icon: <Footprints size={15} aria-hidden="true" /> },
  ];

  return (
    <div className="space-y-6">
      {/* Stitch Top Domain Header & Module Switcher */}
      <div
        className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b"
        style={{ borderColor: 'var(--ad-border)' }}
      >
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2 text-[13px]" style={{ color: 'var(--ad-muted)' }}>
            <button
              type="button"
              onClick={() => onNavigate('home')}
              className="ad-btn-tertiary inline-flex items-center gap-1 p-0 border-0 cursor-pointer text-[13px] font-medium"
            >
              <ArrowLeft size={14} aria-hidden="true" />
              <span>Home</span>
            </button>
            <span>/</span>
            <span className="font-medium" style={{ color: 'var(--ad-text)' }}>
              {module.display_name}
            </span>
            <span>/</span>
            <span className="font-mono-code" style={{ color: 'var(--ad-primary)' }}>
              {module.dataset.dataset_name} · v{module.model_version ?? '0.0.0'}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-[28px] sm:text-[30px] font-bold leading-[1.2] m-0 flex items-center gap-2.5">
              {icon}
              <span>{module.display_name}</span>
            </h1>
            <Badge
              text={
                module.is_available
                  ? 'Experimental academic demo'
                  : 'Check Unavailable'
              }
              variant={module.is_available ? 'success' : 'warning'}
            />
          </div>
        </div>

        {/* Independent Module Quick Switcher */}
        <div
          className="inline-flex flex-wrap items-center p-1 rounded-[10px] border self-start lg:self-center"
          style={{ backgroundColor: 'var(--ad-surface-container)', borderColor: 'var(--ad-border)' }}
        >
          {domainSwitchItems.map((item) => {
            const active = module.domain_key === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => onNavigate(item.key)}
                className="inline-flex items-center gap-1.5 min-h-[38px] px-3 rounded-[8px] border-0 cursor-pointer text-[13px] font-semibold whitespace-nowrap transition-colors"
                style={{
                  backgroundColor: active ? 'var(--ad-surface)' : 'transparent',
                  color: active ? 'var(--ad-primary)' : 'var(--ad-muted)',
                  boxShadow: active ? 'var(--ad-shadow-1)' : 'none',
                }}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Target & Population Banner */}
      <Card>
        <div className="grid grid-cols-1 md:grid-cols-[1.25fr_1fr] gap-4 items-center">
          <div>
            <p className="text-[12px] font-semibold uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
              What this check looks at
            </p>
            <p className="text-[15px] font-medium m-0 leading-relaxed">
              {module.ui.public_target_summary || module.target.name}
            </p>
          </div>
          <div className="ad-panel-low p-3.5">
            <p className="text-[12px] font-semibold uppercase tracking-wider m-0 mb-1" style={{ color: 'var(--ad-muted)' }}>
              Studied cohort
            </p>
            <p className="text-[14px] m-0">{module.target.eligible_population}</p>
          </div>
        </div>
      </Card>

      {!module.is_available ? (
        <Alert
          title={`${module.display_name} estimation is unavailable`}
          message={module.ui.unavailable_message || 'The verified model artifact is unavailable.'}
          variant="warning"
        />
      ) : (
        <>
          <Alert title={nonDiagnosticTitle} message={nonDiagnosticMessage} variant="warning" />

          {/* Workflow step progress & Input Method Bar */}
          <Card>
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <p
                  className="text-[12px] font-semibold uppercase tracking-wider m-0 mb-1"
                  style={{ color: 'var(--ad-muted)' }}
                >
                  Step {stepIndex} of 3
                </p>
                <div className="flex flex-wrap items-center gap-2 text-[14px]">
                  <span
                    style={{
                      fontWeight: step === 'form' ? 700 : 400,
                      color: step === 'form' ? 'var(--ad-primary)' : 'var(--ad-muted)',
                    }}
                  >
                    1. Enter or upload values
                  </span>
                  <span style={{ color: 'var(--ad-muted)' }}>/</span>
                  <span
                    style={{
                      fontWeight: step === 'review' ? 700 : 400,
                      color: step === 'review' ? 'var(--ad-primary)' : 'var(--ad-muted)',
                    }}
                  >
                    2. Review values
                  </span>
                  <span style={{ color: 'var(--ad-muted)' }}>/</span>
                  <span
                    style={{
                      fontWeight: step === 'result' ? 700 : 400,
                      color: step === 'result' ? 'var(--ad-primary)' : 'var(--ad-muted)',
                    }}
                  >
                    3. View score &amp; explanation
                  </span>
                </div>
              </div>

              {step === 'form' && (
                <div
                  role="tablist"
                  aria-label="Input method"
                  className="inline-flex rounded-[10px] p-1 border self-start md:self-center"
                  style={{ borderColor: 'var(--ad-border)', backgroundColor: 'var(--ad-surface-container)' }}
                >
                  <button
                    type="button"
                    role="tab"
                    aria-selected={inputMode === 'manual'}
                    onClick={() => setInputMode('manual')}
                    className="ad-btn min-h-[38px] px-3 text-[13px] border-0"
                    style={{
                      backgroundColor: inputMode === 'manual' ? 'var(--ad-surface)' : 'transparent',
                      color: inputMode === 'manual' ? 'var(--ad-primary)' : 'var(--ad-text)',
                      boxShadow: inputMode === 'manual' ? 'var(--ad-shadow-1)' : 'none',
                    }}
                  >
                    <Edit3 size={15} aria-hidden="true" />
                    <span>Enter manually</span>
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={inputMode === 'report'}
                    onClick={() => setInputMode('report')}
                    className="ad-btn min-h-[38px] px-3 text-[13px] border-0"
                    style={{
                      backgroundColor: inputMode === 'report' ? 'var(--ad-surface)' : 'transparent',
                      color: inputMode === 'report' ? 'var(--ad-primary)' : 'var(--ad-text)',
                      boxShadow: inputMode === 'report' ? 'var(--ad-shadow-1)' : 'none',
                    }}
                  >
                    <Upload size={15} aria-hidden="true" />
                    <span>Upload a supported report</span>
                  </button>
                </div>
              )}
            </div>
          </Card>

          {/* STEP 1A: REPORT UPLOAD MODE (8 cols + 4 cols rail) */}
          {step === 'form' && inputMode === 'report' && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              <div className="lg:col-span-8">
                <Card>
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-3 mb-4 border-b" style={{ borderColor: 'var(--ad-border-subtle)' }}>
                    <div>
                      <h2 className="text-[20px] font-semibold leading-[1.3] m-0 flex items-center gap-2">
                        <FileSpreadsheet size={20} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />
                        <span>Upload a supported structured report</span>
                      </h2>
                      <p className="text-[13px] m-0 mt-1" style={{ color: 'var(--ad-muted)' }}>
                        CSV (<code>feature_key,value</code>) or JSON (<code>{`{"features": {...}}`}</code>)
                      </p>
                    </div>
                    <Badge text="CSV / JSON" variant="neutral" />
                  </div>

                  <p className="text-[14px] m-0 mb-4 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                    Extracted values are candidates only: you must inspect and explicitly confirm every
                    field before running estimation. Reports stay in temporary session memory only.
                  </p>

                  {/* Dropzone */}
                  <div
                    onDragOver={(e) => {
                      e.preventDefault();
                      setIsDraggingFile(true);
                    }}
                    onDragLeave={() => setIsDraggingFile(false)}
                    onDrop={handleDropFile}
                    className="rounded-[12px] border-2 border-dashed p-5 mb-4 transition-colors"
                    style={{
                      borderColor: isDraggingFile ? 'var(--ad-primary)' : 'var(--ad-border)',
                      backgroundColor: 'var(--ad-surface-low)',
                    }}
                  >
                    <label
                      htmlFor={`${module.domain_key}-report-file`}
                      className="block text-[14px] font-semibold mb-2"
                    >
                      Choose structured report file (.csv or .json)
                    </label>
                    <input
                      id={`${module.domain_key}-report-file`}
                      type="file"
                      accept=".csv,.json"
                      onChange={handleFileUpload}
                      disabled={reportParsing}
                      className="block w-full text-[14px] p-2.5 rounded-[8px] border cursor-pointer"
                      style={{
                        borderColor: 'var(--ad-border)',
                        backgroundColor: 'var(--ad-surface)',
                        color: 'var(--ad-text)',
                      }}
                    />
                    {reportFileName && (
                      <p className="text-[13px] mt-2.5 m-0" style={{ color: 'var(--ad-muted)' }}>
                        Selected file: <strong style={{ color: 'var(--ad-text)' }}>{reportFileName}</strong>
                        {reportParsing ? ' — extracting values...' : ''}
                      </p>
                    )}
                  </div>

                  {reportErrors.length > 0 && (
                    <div className="mb-4">
                      <Alert
                        title="Report extraction issues"
                        message={
                          <ul className="m-0 pl-5 space-y-1">
                            {reportErrors.map((err, i) => (
                              <li key={i}>{err}</li>
                            ))}
                          </ul>
                        }
                        variant="error"
                      />
                    </div>
                  )}

                  {candidateStrings && (
                    <form onSubmit={handleConfirmReportSubmit} noValidate className="space-y-4 mt-4">
                      <Alert
                        title="Candidate values extracted"
                        message="Review or edit every extracted value below, then confirm before continuing."
                        variant="success"
                      />

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        {sortedFeatures.map((feat) => {
                          const key = feat.feature_key;
                          const val = candidateStrings[key] ?? '';
                          const err = fieldErrors[key];
                          const isBlank = val.trim() === '';
                          return (
                            <div key={key} className="ad-panel-low p-3 space-y-1.5">
                              <div className="flex items-center justify-between gap-2">
                                <label htmlFor={`rep-${key}`} className="text-[13px] font-semibold">
                                  {formatInputLabel(feat)}
                                </label>
                                <span
                                  className="text-[11px] font-mono-code font-semibold"
                                  style={{ color: isBlank ? 'var(--ad-warning)' : 'var(--ad-success)' }}
                                >
                                  {isBlank ? 'Needs review' : 'Extracted'}
                                </span>
                              </div>
                              {feat.data_type === 'category' ? (
                                <select
                                  id={`rep-${key}`}
                                  value={val}
                                  onChange={(e) =>
                                    setCandidateStrings((prev) => ({
                                      ...(prev || {}),
                                      [key]: e.target.value,
                                    }))
                                  }
                                  className={`ad-input ${err ? 'ad-input-error' : ''}`}
                                >
                                  <option value="">Choose an option</option>
                                  {feat.allowed_values.map((opt) => (
                                    <option key={String(opt)} value={String(opt)}>
                                      {getCategoryLabel(key, opt)}
                                    </option>
                                  ))}
                                </select>
                              ) : (
                                <input
                                  id={`rep-${key}`}
                                  type="number"
                                  step={feat.data_type === 'integer' ? '1' : '0.1'}
                                  min={feat.minimum_value ?? undefined}
                                  max={feat.maximum_value ?? undefined}
                                  value={val}
                                  onChange={(e) =>
                                    setCandidateStrings((prev) => ({
                                      ...(prev || {}),
                                      [key]: e.target.value,
                                    }))
                                  }
                                  className={`ad-input ${err ? 'ad-input-error' : ''}`}
                                />
                              )}
                              {err && (
                                <p className="text-[12px] mt-1 m-0" style={{ color: 'var(--ad-error)' }}>
                                  {err}
                                </p>
                              )}
                            </div>
                          );
                        })}
                      </div>

                      <div className="ad-panel-container p-3.5">
                        <label className="flex items-start gap-2.5 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={reportConfirmedChecked}
                            onChange={(e) => setReportConfirmedChecked(e.target.checked)}
                            className="mt-1 w-4 h-4"
                          />
                          <span className="text-[14px]">
                            I have reviewed these extracted values and confirm they are correct for
                            estimation.
                          </span>
                        </label>
                      </div>

                      <div className="flex flex-wrap gap-3 pt-1">
                        <button type="submit" className="ad-btn ad-btn-primary">
                          <span>Proceed with Confirmed Values</span>
                          <ArrowRight size={17} aria-hidden="true" />
                        </button>
                        <button type="button" onClick={handleReset} className="ad-btn ad-btn-secondary">
                          <RotateCcw size={16} aria-hidden="true" />
                          <span>Clear Upload &amp; Reset</span>
                        </button>
                      </div>
                    </form>
                  )}
                </Card>
              </div>

              <div className="lg:col-span-4">
                <EvaluationSnapshotCard
                  module={module}
                  evalMetricsMap={evalMetricsMap}
                  subtitle={snapshotSubtitle}
                  onOpenAbout={onOpenAbout}
                />
              </div>
            </div>
          )}

          {/* STEP 1B: MANUAL INPUT FORM (8 cols + 4 cols rail) */}
          {step === 'form' && inputMode === 'manual' && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              <div className="lg:col-span-8">
                <Card>
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-3 mb-5 border-b" style={{ borderColor: 'var(--ad-border-subtle)' }}>
                    <div>
                      <h2 className="text-[20px] font-semibold leading-[1.3] m-0">
                        Enter the supported values
                      </h2>
                      <p className="text-[13px] m-0 mt-1" style={{ color: 'var(--ad-muted)' }}>
                        Fields marked * are required. Enter a value within the displayed range.
                      </p>
                    </div>
                    <span className="text-[12px] font-mono-code" style={{ color: 'var(--ad-muted)' }}>
                      {sortedFeatures.length} supported fields
                    </span>
                  </div>

                  <fieldset className="min-w-0 p-0 mb-5 border-0">
                    <legend className="text-[14px] font-semibold mb-1">Load fictional demo data</legend>
                    <p className="text-[13px] mt-0 mb-2" style={{ color: 'var(--ad-muted)' }}>
                      A preset replaces the values in this form. You can edit them before reviewing.
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {demoInputs[module.domain_key].map((preset, index) => (
                        <button
                          key={index}
                          type="button"
                          className="ad-btn ad-btn-secondary"
                          onClick={() => loadDemoInputs(preset)}
                        >
                          Demo Data {index + 1}
                        </button>
                      ))}
                    </div>
                  </fieldset>

                  {Object.keys(fieldErrors).length > 0 && (
                    <div className="mb-4">
                      <Alert
                        title="Please check the highlighted values"
                        message={
                          <ul className="m-0 pl-5 space-y-1">
                            {Object.values(fieldErrors).map((err, i) => (
                              <li key={i}>{err}</li>
                            ))}
                          </ul>
                        }
                        variant="error"
                      />
                    </div>
                  )}

                  <form onSubmit={handleManualSubmit} noValidate className="space-y-5">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {sortedFeatures.map((feat) => {
                        const key = feat.feature_key;
                        const val = formStrings[key] ?? '';
                        const err = fieldErrors[key];

                        return (
                          <div key={key} className="space-y-1">
                            <div className="flex items-baseline justify-between gap-2">
                              <label htmlFor={`field-${key}`} className="block text-[14px] font-semibold">
                                {formatInputLabel(feat)}
                              </label>
                              {feat.minimum_value !== null && feat.maximum_value !== null && (
                                <span className="text-[12px] font-mono-code tabular-nums shrink-0" style={{ color: 'var(--ad-muted)' }}>
                                  {feat.minimum_value}–{feat.maximum_value}
                                </span>
                              )}
                            </div>

                            {feat.data_type === 'category' ? (
                              <select
                                id={`field-${key}`}
                                value={val}
                                onChange={(e) => {
                                  const v = e.target.value;
                                  setFormStrings((prev) => ({ ...prev, [key]: v }));
                                  if (fieldErrors[key]) {
                                    setFieldErrors((prev) => {
                                      const copy = { ...prev };
                                      delete copy[key];
                                      return copy;
                                    });
                                  }
                                }}
                                aria-invalid={Boolean(err)}
                                aria-describedby={`help-${key}`}
                                className={`ad-input ${err ? 'ad-input-error' : ''}`}
                              >
                                <option value="">Choose an option</option>
                                {feat.allowed_values.map((opt) => (
                                  <option key={String(opt)} value={String(opt)}>
                                    {getCategoryLabel(key, opt)}
                                  </option>
                                ))}
                              </select>
                            ) : (
                              <div className="relative flex items-center">
                                <input
                                  id={`field-${key}`}
                                  type="number"
                                  step={feat.data_type === 'integer' ? '1' : '0.1'}
                                  min={feat.minimum_value ?? undefined}
                                  max={feat.maximum_value ?? undefined}
                                  value={val}
                                  onChange={(e) => {
                                    const v = e.target.value;
                                    setFormStrings((prev) => ({ ...prev, [key]: v }));
                                    if (fieldErrors[key]) {
                                      setFieldErrors((prev) => {
                                        const copy = { ...prev };
                                        delete copy[key];
                                        return copy;
                                      });
                                    }
                                  }}
                                  placeholder={
                                    feat.minimum_value !== null && feat.maximum_value !== null
                                      ? `${feat.minimum_value} – ${feat.maximum_value}`
                                      : ''
                                  }
                                  aria-invalid={Boolean(err)}
                                  aria-describedby={`help-${key}`}
                                  className={`ad-input ${feat.unit ? (feat.unit.length > 6 ? 'pr-28' : 'pr-20') : ''} ${err ? 'ad-input-error' : ''}`}
                                />
                                {feat.unit && (
                                  <span
                                    aria-hidden="true"
                                    className="absolute right-3 text-[12px] font-mono-code pointer-events-none"
                                    style={{ color: 'var(--ad-muted)' }}
                                  >
                                    {feat.unit}
                                  </span>
                                )}
                              </div>
                            )}

                            <p id={`help-${key}`} className="text-[12px] m-0 leading-snug" style={{ color: 'var(--ad-muted)' }}>
                              {formatInputHelp(feat)}
                            </p>
                            {err && (
                              <p className="text-[12px] mt-1 m-0 font-medium" style={{ color: 'var(--ad-error)' }}>
                                {err}
                              </p>
                            )}
                          </div>
                        );
                      })}
                    </div>

                    <div
                      className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t"
                      style={{ borderColor: 'var(--ad-border-subtle)' }}
                    >
                      <button type="button" onClick={handleReset} className="ad-btn ad-btn-secondary">
                        <RotateCcw size={16} aria-hidden="true" />
                        <span>Clear form</span>
                      </button>
                      <button type="submit" className="ad-btn ad-btn-primary">
                        <span>Review values</span>
                        <ArrowRight size={17} aria-hidden="true" />
                      </button>
                    </div>
                  </form>
                </Card>
              </div>

              <div className="lg:col-span-4">
                <EvaluationSnapshotCard
                  module={module}
                  evalMetricsMap={evalMetricsMap}
                  subtitle={snapshotSubtitle}
                  onOpenAbout={onOpenAbout}
                />
              </div>
            </div>
          )}

          {/* STEP 2: PRE-PREDICTION REVIEW */}
          {step === 'review' && (
            <Card>
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4 pb-3 border-b" style={{ borderColor: 'var(--ad-border-subtle)' }}>
                <div>
                  <h2 className="text-[20px] font-semibold leading-[1.3] m-0">
                    Review before estimating
                  </h2>
                  <p className="text-[14px] m-0 mt-1" style={{ color: 'var(--ad-muted)' }}>
                    Confirm the exact inputs below before sending them to {module.display_name} (v{module.model_version}).
                  </p>
                </div>
                <Badge text={module.model.algorithm_name} variant="info" />
              </div>

              {predictError && (
                <div className="mb-4">
                  <Alert title="Prediction error" message={predictError} variant="error" />
                </div>
              )}

              <div className="overflow-x-auto rounded-[10px] border mb-5" style={{ borderColor: 'var(--ad-border)' }}>
                <table className="w-full text-left border-collapse text-[14px]">
                  <thead>
                    <tr style={{ backgroundColor: 'var(--ad-surface-container)', borderBottom: '1px solid var(--ad-border)' }}>
                      <th className="py-2.5 px-4 font-semibold">Feature</th>
                      <th className="py-2.5 px-4 font-semibold">Value</th>
                      <th className="py-2.5 px-4 font-semibold">Unit</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sortedFeatures.map((feat) => {
                      const val = confirmedInputs[feat.feature_key];
                      const displayVal =
                        feat.data_type === 'category'
                          ? getCategoryLabel(feat.feature_key, val)
                          : String(val ?? '—');
                      return (
                        <tr
                          key={feat.feature_key}
                          style={{ borderBottom: '1px solid var(--ad-border-subtle)' }}
                        >
                          <td className="py-2.5 px-4 font-medium">{feat.display_label}</td>
                          <td className="py-2.5 px-4 font-mono-code tabular-nums">{displayVal}</td>
                          <td className="py-2.5 px-4" style={{ color: 'var(--ad-muted)' }}>
                            {feat.unit || '—'}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <label className="flex items-start gap-2.5 cursor-pointer text-[13px] max-w-[52ch]">
                  <input
                    type="checkbox"
                    checked={demoAcknowledged}
                    onChange={(event) => setDemoAcknowledged(event.target.checked)}
                    className="mt-0.5 w-4 h-4"
                  />
                  <span>I understand this is an experimental academic-demo score, not a diagnosis, probability, future-risk estimate, or medical recommendation.</span>
                </label>
                <button
                  type="button"
                  onClick={() => setStep('form')}
                  disabled={predicting || !demoAcknowledged}
                  className="ad-btn ad-btn-secondary"
                >
                  <Edit3 size={16} aria-hidden="true" />
                  <span>Edit information</span>
                </button>
                <button
                  type="button"
                  onClick={handleRunPrediction}
                  disabled={predicting}
                  aria-busy={predicting}
                  className="ad-btn ad-btn-primary"
                >
                  <span>{predicting ? 'Calculating model score...' : 'View model estimate'}</span>
                  <ArrowRight size={17} aria-hidden="true" />
                </button>
              </div>
            </Card>
          )}

          {/* STEP 3: RESULT PRESENTATION (Stitch 12-Col Breakdown) */}
          {step === 'result' && result && (
            <div className="space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-[24px] font-bold leading-[1.25] m-0">
                  Your model estimate and factor explanation
                </h2>
                <span className="text-[13px] font-mono-code" style={{ color: 'var(--ad-muted)' }}>
                  Model v{result.model_version} · Experimental academic demo
                </span>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                {/* 5 Cols: Primary Estimate Card + Score Spectrum Bar + Values Used */}
                <div className="lg:col-span-5 space-y-4">
                  <Card status="warning">
                    {(() => {
                      const out = getPredictionOutputDisplay(result.output, module);
                      const numVal = Number(result.output.value);
                      const pct = Math.max(0, Math.min(100, numVal * 100));
                      const cutoffPct =
                        module.model.threshold_value !== null
                          ? Math.max(0, Math.min(100, module.model.threshold_value * 100))
                          : null;

                      return (
                        <div className="space-y-4">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span
                              className="text-[12px] font-semibold uppercase tracking-wider"
                              style={{ color: 'var(--ad-muted)' }}
                            >
                              {out.label}
                            </span>
                            {cutoffPct !== null && (
                              <Badge
                                text={
                                  pct >= cutoffPct
                                    ? `Above ${cutoffPct.toFixed(0)}% cutoff`
                                    : `Below ${cutoffPct.toFixed(0)}% cutoff`
                                }
                                variant={pct >= cutoffPct ? 'warning' : 'success'}
                              />
                            )}
                          </div>

                          <p className="text-[42px] font-bold font-mono-code tabular-nums leading-[1.08] m-0" style={{ color: 'var(--ad-primary)' }}>
                            {out.displayValue}
                          </p>

                          {/* Spectrum Bar */}
                          {numVal >= 0 && numVal <= 1 && (
                            <div className="ad-panel-low p-3 space-y-2">
                              <div className="flex justify-between text-[11px] font-mono-code" style={{ color: 'var(--ad-muted)' }}>
                                <span>0% (Lower)</span>
                                {cutoffPct !== null && (
                                  <span style={{ color: 'var(--ad-primary)' }}>
                                    Operating cutoff {cutoffPct.toFixed(0)}%
                                  </span>
                                )}
                                <span>100% (Higher)</span>
                              </div>
                              <div
                                className="relative w-full h-3 rounded-full overflow-hidden"
                                style={{ backgroundColor: 'var(--ad-surface-high)' }}
                              >
                                {cutoffPct !== null && (
                                  <div
                                    aria-hidden="true"
                                    className="absolute top-0 bottom-0 w-0.5 z-10"
                                    style={{ left: `${cutoffPct}%`, backgroundColor: 'var(--ad-text)' }}
                                  />
                                )}
                                <div
                                  className="h-full rounded-full"
                                  style={{ width: `${pct}%`, backgroundColor: 'var(--ad-primary)' }}
                                />
                              </div>
                            </div>
                          )}

                          <p className="text-[14px] m-0 leading-relaxed">
                            <strong>Target:</strong> {result.target_name}
                          </p>
                          <p className="text-[13px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
                            {out.note}
                          </p>
                        </div>
                      );
                    })()}
                  </Card>

                  <Card>
                    <button
                      type="button"
                      onClick={() => setShowUsedValues((v) => !v)}
                      aria-expanded={showUsedValues}
                      className="ad-btn ad-btn-tertiary w-full justify-between px-0 min-h-[36px]"
                    >
                      <span>Review values used ({sortedFeatures.length})</span>
                      {showUsedValues ? (
                        <ChevronUp size={18} aria-hidden="true" />
                      ) : (
                        <ChevronDown size={18} aria-hidden="true" />
                      )}
                    </button>
                    {showUsedValues && (
                      <div className="overflow-x-auto mt-3">
                        <table className="w-full text-left border-collapse text-[13px]">
                          <thead>
                            <tr style={{ borderBottom: '1px solid var(--ad-border)' }}>
                              <th className="py-1.5 pr-3 font-semibold">Feature</th>
                              <th className="py-1.5 pr-3 font-semibold">Value</th>
                              <th className="py-1.5 font-semibold">Unit</th>
                            </tr>
                          </thead>
                          <tbody>
                            {sortedFeatures.map((feat) => {
                              const val = result.values_used[feat.feature_key];
                              const displayVal =
                                feat.data_type === 'category'
                                  ? getCategoryLabel(feat.feature_key, val)
                                  : String(val ?? '—');
                              return (
                                <tr
                                  key={feat.feature_key}
                                  style={{ borderBottom: '1px solid var(--ad-border-subtle)' }}
                                >
                                  <td className="py-1.5 pr-3">{feat.display_label}</td>
                                  <td className="py-1.5 pr-3 font-mono-code tabular-nums">{displayVal}</td>
                                  <td className="py-1.5" style={{ color: 'var(--ad-muted)' }}>
                                    {feat.unit || '—'}
                                  </td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </Card>
                </div>

                {/* 7 Cols: SHAP Feature Attribution */}
                <div className="lg:col-span-7">
                  <Card>
                    <div
                      className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 mb-4 border-b"
                      style={{ borderColor: 'var(--ad-border-subtle)' }}
                    >
                      <div>
                        <h3 className="text-[20px] font-semibold leading-[1.3] m-0">
                          Factors that influenced this score
                        </h3>
                        <p className="text-[13px] m-0 mt-1" style={{ color: 'var(--ad-muted)' }}>
                          {result.explanation.method} · Model behavior only, not medical causes.
                        </p>
                      </div>
                      <div className="flex items-center gap-3 text-[12px] shrink-0">
                        <span className="inline-flex items-center gap-1.5">
                          <span className="w-2.5 h-2.5 rounded-[2px]" style={{ backgroundColor: 'var(--ad-primary)' }} />
                          <span>Higher (+)</span>
                        </span>
                        <span className="inline-flex items-center gap-1.5">
                          <span className="w-2.5 h-2.5 rounded-[2px]" style={{ backgroundColor: 'var(--ad-secondary)' }} />
                          <span>Lower (−)</span>
                        </span>
                      </div>
                    </div>

                    <HorizontalSignedChart
                      title="SHAP feature contributions"
                      rows={result.explanation.features.map((item) => ({
                        label: featureLabelMap.get(item.feature_key)?.display_label ?? item.feature_key,
                        value: item.contribution,
                      }))}
                      xAxisLabel="Positive values pushed the model output higher; negative values pushed it lower (log-odds space)."
                    />

                    <div className="mt-4 pt-3 border-t" style={{ borderColor: 'var(--ad-border-subtle)' }}>
                      <button
                        type="button"
                        onClick={() => setShowExactContribs((v) => !v)}
                        aria-expanded={showExactContribs}
                        className="ad-btn ad-btn-tertiary w-full justify-between px-0 min-h-[36px]"
                      >
                        <span>View exact contributions</span>
                        {showExactContribs ? (
                          <ChevronUp size={18} aria-hidden="true" />
                        ) : (
                          <ChevronDown size={18} aria-hidden="true" />
                        )}
                      </button>
                      {showExactContribs && (
                        <div className="overflow-x-auto mt-3">
                          <table className="w-full text-left border-collapse text-[13px]">
                            <thead>
                              <tr style={{ borderBottom: '1px solid var(--ad-border)' }}>
                                <th className="py-1.5 pr-3 font-semibold">Feature</th>
                                <th className="py-1.5 pr-3 font-semibold">Direction</th>
                                <th className="py-1.5 font-semibold text-right">Contribution</th>
                              </tr>
                            </thead>
                            <tbody>
                              {result.explanation.features.map((item) => (
                                <tr
                                  key={item.feature_key}
                                  style={{ borderBottom: '1px solid var(--ad-border-subtle)' }}
                                >
                                  <td className="py-1.5 pr-3">
                                    {featureLabelMap.get(item.feature_key)?.display_label ??
                                      item.feature_key}
                                  </td>
                                  <td className="py-1.5 pr-3">
                                    {item.direction === 'increased_model_output'
                                      ? 'Higher model output'
                                      : item.direction === 'decreased_model_output'
                                        ? 'Lower model output'
                                        : 'Neutral'}
                                  </td>
                                  <td className="py-1.5 text-right font-mono-code tabular-nums">
                                    {item.contribution > 0 ? '+' : ''}
                                    {item.contribution.toFixed(4)}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  </Card>
                </div>
              </div>

              {/* Secondary LIME explanation */}
              <Card>
                <button
                  type="button"
                  onClick={() => setShowLimeDetails((v) => !v)}
                  aria-expanded={showLimeDetails}
                  className="ad-btn ad-btn-tertiary w-full justify-between px-0 min-h-[36px]"
                >
                  <span>Technical explanation details (secondary LIME surrogate)</span>
                  {showLimeDetails ? (
                    <ChevronUp size={18} aria-hidden="true" />
                  ) : (
                    <ChevronDown size={18} aria-hidden="true" />
                  )}
                </button>
                {showLimeDetails && (
                  <div className="mt-3 space-y-4">
                    <p className="text-[14px] m-0" style={{ color: 'var(--ad-muted)' }}>
                      {result.lime_explanation.scope}
                    </p>
                    {result.lime_explanation.features &&
                    result.lime_explanation.features.length > 0 &&
                    !result.lime_explanation.error ? (
                      <HorizontalSignedChart
                        title="LIME local surrogate weights"
                        rows={result.lime_explanation.features.map((item) => ({
                          label:
                            featureLabelMap.get(item.feature_key)?.display_label ?? item.feature_key,
                          value: item.contribution,
                        }))}
                        xAxisLabel="Approximate local linear surrogate weights around your entered values."
                      />
                    ) : (
                      <Alert
                        title="LIME unavailable"
                        message="LIME is unavailable for this estimate. The primary SHAP explanation is shown above."
                        variant="info"
                      />
                    )}
                  </div>
                )}
              </Card>

              <Alert
                title="Model Limitations & Non-Diagnostic Notice"
                message={
                  <ul className="m-0 pl-5 space-y-1">
                    {result.limitations.map((lim, idx) => (
                      <li key={idx}>{lim}</li>
                    ))}
                  </ul>
                }
                variant="warning"
              />

              <div className="flex flex-wrap gap-3">
                <button type="button" onClick={handleReset} className="ad-btn ad-btn-primary">
                  <RotateCcw size={17} aria-hidden="true" />
                  <span>Start New Estimate</span>
                </button>
                <button type="button" onClick={onOpenAbout} className="ad-btn ad-btn-secondary">
                  <FileText size={17} aria-hidden="true" />
                  <span>Read model documentation</span>
                </button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function EvaluationSnapshotCard({
  module,
  evalMetricsMap,
  subtitle,
  onOpenAbout,
}: {
  module: ModuleDetails;
  evalMetricsMap: Record<string, number>;
  subtitle: string;
  onOpenAbout: () => void;
}) {
  return (
    <div className="space-y-4">
      <Card>
        <h3 className="text-[18px] font-semibold m-0 mb-1.5">Study evaluation snapshot</h3>
        <p className="text-[13px] m-0 mb-4 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
          {subtitle}
        </p>

        {module.evaluations[0]?.metrics_status === 'source_reported_not_independently_reproduced' && (
          <Alert
            title="Legacy source-reported metrics"
            message="These figures were copied from the supplied AI Studio configuration and have not been independently reproduced by this Python project."
            variant="warning"
          />
        )}

        <div className="grid grid-cols-2 gap-2.5 mb-4">
          {[
            { label: 'ROC-AUC', key: 'roc_auc' },
            { label: 'Recall', key: 'recall' },
            { label: 'Specificity', key: 'specificity' },
            { label: 'Accuracy', key: 'accuracy' },
          ].map((m) => (
            <div key={m.key} className="ad-panel-low p-3">
              <div className="text-[12px]" style={{ color: 'var(--ad-muted)' }}>
                {m.label}
              </div>
              <div className="text-[19px] font-bold font-mono-code tabular-nums mt-0.5">
                {evalMetricsMap[m.key] !== undefined ? evalMetricsMap[m.key].toFixed(4) : 'N/A'}
              </div>
            </div>
          ))}
        </div>

        <div className="ad-panel-container p-3 space-y-1.5 text-[12px] mb-4">
          <div className="flex justify-between gap-2">
            <span style={{ color: 'var(--ad-muted)' }}>Algorithm</span>
            <span className="font-medium text-right">{module.model.algorithm_name}</span>
          </div>
          <div className="flex justify-between gap-2">
            <span style={{ color: 'var(--ad-muted)' }}>Operating cutoff</span>
            <span className="font-mono-code tabular-nums">
              {module.model.threshold_value !== null ? module.model.threshold_value : 'N/A'}
            </span>
          </div>
          <div className="flex justify-between gap-2">
            <span style={{ color: 'var(--ad-muted)' }}>Calibration</span>
            <span className="font-medium">
              Experimental score
            </span>
          </div>
        </div>

        <p className="text-[13px] m-0 mb-4 flex items-start gap-2 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
          <AlertTriangle
            size={15}
            aria-hidden="true"
            className="shrink-0 mt-0.5"
            style={{ color: 'var(--ad-warning)' }}
          />
          <span>
            {`Experimental academic-demo score (${module.model.algorithm_name} v${module.model_version}); not a probability, diagnosis, future-risk estimate, or medical recommendation.`}
          </span>
        </p>

        <button type="button" onClick={onOpenAbout} className="ad-btn ad-btn-secondary w-full">
          <FileText size={16} aria-hidden="true" />
          <span>Read full model card</span>
        </button>
      </Card>

      <Card>
        <h3 className="text-[16px] font-semibold m-0 mb-1.5 flex items-center gap-2">
          <ShieldCheck size={18} aria-hidden="true" style={{ color: 'var(--ad-success)' }} />
          <span>Temporary session privacy</span>
        </h3>
        <p className="text-[13px] m-0 leading-relaxed" style={{ color: 'var(--ad-muted)' }}>
          Values you enter or upload remain temporary in session memory and are never saved to a
          database.
        </p>
      </Card>
    </div>
  );
}
