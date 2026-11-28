import React from 'react';
import { Droplets } from 'lucide-react';
import { DomainAssessmentWorkflow } from '../components/DomainAssessmentWorkflow';
import type { ModuleDetails } from '../../shared/types';
import type { RouteKey } from '../components/Shell';

const DIABETES_CATEGORY_LABELS: Record<string, Record<number, string>> = {
  age_group: {
    1: '18–24', 2: '25–29', 3: '30–34', 4: '35–39', 5: '40–44', 6: '45–49', 7: '50–54',
    8: '55–59', 9: '60–64', 10: '65–69', 11: '70–74', 12: '75–79', 13: '80+',
  },
  recorded_sex: { 0: 'Female', 1: 'Male' },
  current_smoker: { 0: 'No', 1: 'Yes' },
  leisure_time_activity: { 0: 'No', 1: 'Yes' },
  general_health: { 1: 'Excellent', 2: 'Very good', 3: 'Good', 4: 'Fair', 5: 'Poor' },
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
      nonDiagnosticTitle="Experimental all-adult survey-model demonstration"
      nonDiagnosticMessage="This BRFSS model was developed for an all-adult U.S. survey cohort, including recorded female and male categories. Its fixed threshold has low recall, so it cannot classify, screen, diagnose, reassure, or guide medical decisions for an individual."
      snapshotSubtitle={`Exploratory, unweighted BRFSS 2023 evaluation (n=${module.evaluations[0]?.sample_count ?? 'not available'}); previously used in this project, not a final independent test. ROC-AUC is not an individual probability or diagnosis.`}
      onNavigate={onNavigate}
      onOpenAbout={onOpenAbout}
    />
  );
}
