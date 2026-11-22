import React from 'react';
import { Footprints } from 'lucide-react';
import { DomainAssessmentWorkflow } from '../components/DomainAssessmentWorkflow';
import type { ModuleDetails } from '../../shared/types';
import type { RouteKey } from '../components/Shell';

const LIFESTYLE_CATEGORY_LABELS: Record<string, Record<number, string>> = {
  sex: { 0: 'Female', 1: 'Male' },
  current_smoker: { 0: 'No (non-smoker / former)', 1: 'Yes (current smoker)' },
};

export function LifestylePage({
  module,
  onNavigate,
  onOpenAbout,
}: {
  module: ModuleDetails;
  onNavigate: (route: RouteKey) => void;
  onOpenAbout: () => void;
}) {
  return (
    <DomainAssessmentWorkflow
      module={module}
      icon={<Footprints size={28} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />}
      categoryLabels={LIFESTYLE_CATEGORY_LABELS}
      nonDiagnosticTitle="This check describes survey health patterns — not causes"
      nonDiagnosticMessage="It estimates patterns associated with fair or poor self-rated general health in CDC NHANES adults using sleep, activity, sedentary time, work hours, smoking, alcohol, and BMI. Factors are non-causal associations and are not medical advice."
      snapshotSubtitle={`Measured once on untouched CDC NHANES 2021–2023 adults (n=${module.evaluations[0]?.sample_count ?? 8150}). Calibration was fitted on NHANES 2017–March 2020 (Brier 0.1358).`}
      onNavigate={onNavigate}
      onOpenAbout={onOpenAbout}
    />
  );
}
