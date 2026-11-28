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
      nonDiagnosticTitle="Experimental self-rated health demonstration"
      nonDiagnosticMessage="This trained NHANES model explores patterns associated with a fair or poor self-rating of general health. The score is for academic demonstration only. Use a healthcare professional for medical decisions."
      snapshotSubtitle={`Exploratory, unweighted NHANES 2017–March 2020 evaluation (n=${module.evaluations[0]?.sample_count?.toLocaleString() ?? 'unavailable'}). The model detected 27.8% of fair or poor responses at the study cutoff.`}
      onNavigate={onNavigate}
      onOpenAbout={onOpenAbout}
    />
  );
}
