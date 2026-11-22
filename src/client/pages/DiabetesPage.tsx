import React from 'react';
import { Droplets } from 'lucide-react';
import { DomainAssessmentWorkflow } from '../components/DomainAssessmentWorkflow';
import type { ModuleDetails } from '../../shared/types';
import type { RouteKey } from '../components/Shell';

const DIABETES_CATEGORY_LABELS: Record<string, Record<number, string>> = {
  sex: { 0: 'Female', 1: 'Male' },
  hypertension_history: { 0: 'No', 1: 'Yes' },
  general_health: {
    1: 'Excellent',
    2: 'Very good',
    3: 'Good',
    4: 'Fair',
    5: 'Poor',
  },
  current_smoker: { 0: 'No (non-smoker / former)', 1: 'Yes (current smoker)' },
};

export function DiabetesPage({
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
      icon={<Droplets size={28} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />}
      categoryLabels={DIABETES_CATEGORY_LABELS}
      nonDiagnosticTitle="This check does not diagnose diabetes"
      nonDiagnosticMessage="It estimates non-laboratory patterns linked to elevated glycohemoglobin (HbA1c >= 6.5%) in CDC NHANES adults. Only laboratory HbA1c or glucose testing interpreted by a clinician can diagnose diabetes or prediabetes."
      snapshotSubtitle={`Measured once on untouched CDC NHANES 2021–2023 adults (n=${module.evaluations[0]?.sample_count ?? 6002}). Calibration was fitted on NHANES 2017–March 2020 (Brier 0.0919).`}
      onNavigate={onNavigate}
      onOpenAbout={onOpenAbout}
    />
  );
}
