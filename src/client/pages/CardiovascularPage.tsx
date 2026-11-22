import React from 'react';
import { HeartPulse } from 'lucide-react';
import { DomainAssessmentWorkflow } from '../components/DomainAssessmentWorkflow';
import type { ModuleDetails } from '../../shared/types';
import type { RouteKey } from '../components/Shell';

const CARDIO_CATEGORY_LABELS: Record<string, Record<number, string>> = {
  sex: { 0: 'Female', 1: 'Male' },
  cp: {
    1: 'Typical angina',
    2: 'Atypical angina',
    3: 'Non-anginal pain',
    4: 'Asymptomatic',
  },
  fbs: { 0: 'No (<= 120 mg/dl)', 1: 'Yes (> 120 mg/dl)' },
  restecg: {
    0: 'Normal',
    1: 'ST-T wave abnormality',
    2: 'Left ventricular hypertrophy',
  },
  exang: { 0: 'No', 1: 'Yes' },
  slope: { 1: 'Upsloping', 2: 'Flat', 3: 'Downsloping' },
  thal: { 3: 'Normal', 6: 'Fixed defect', 7: 'Reversible defect' },
};

export function CardiovascularPage({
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
      icon={<HeartPulse size={28} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />}
      categoryLabels={CARDIO_CATEGORY_LABELS}
      nonDiagnosticTitle="This check does not diagnose heart disease"
      nonDiagnosticMessage="It compares the values you enter with patterns from a specific Cleveland Clinic study group. It cannot confirm, rule out, or diagnose a condition and does not provide treatment advice."
      snapshotSubtitle={`Measured on the held-out ${module.evaluations[0]?.sample_count ?? 61}-record Cleveland Clinic test split (seed 42). These are cohort metrics, not personal guarantees.`}
      onNavigate={onNavigate}
      onOpenAbout={onOpenAbout}
    />
  );
}
