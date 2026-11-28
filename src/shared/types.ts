export type DomainKey = 'cardiovascular' | 'diabetes' | 'lifestyle';

export type DataType = 'integer' | 'number' | 'category' | 'boolean';

export interface FeatureDefinition {
  feature_key: string;
  display_label: string;
  data_type: DataType;
  unit: string | null;
  required: boolean;
  minimum_value: number | null;
  maximum_value: number | null;
  allowed_values: Array<number | string>;
  description: string;
  display_order: number;
}

export interface ModuleEvaluationMetric {
  metric_key: string;
  metric_value: number;
}

export interface ModuleEvaluation {
  evaluation_stage?: string;
  evaluation_label?: string;
  sample_count?: number;
  split_seed?: number;
  split_description?: string;
  metrics_status?: string;
  metrics?: ModuleEvaluationMetric[];
  accuracy?: number;
  precision?: number;
  recall?: number;
  specificity?: number;
  f1?: number;
  roc_auc?: number;
  brier_score?: number;
  roc_auc_ci?: [number, number];
  recall_ci?: [number, number];
  confusion_matrix?: {
    tn: number;
    fp: number;
    fn: number;
    tp: number;
  };
  train_samples?: number;
  val_samples?: number;
  test_samples?: number;
  metrics_notes?: string;
}

export interface SubgroupMetric {
  label: string;
  sample_count?: number;
  accuracy?: number;
  precision?: number;
  recall?: number;
  roc_auc?: number;
  notes?: string;
}

export interface GlobalImportanceItem {
  feature_key: string;
  display_label: string;
  importance: number;
  raw_value: number;
}

export interface ModuleDetails {
  domain_key: DomainKey;
  display_name: string;
  status: 'active' | 'in_progress' | 'archived';
  is_published: boolean;
  is_available: boolean;
  model_version: string | null;
  model_status: string;
  release_decision: string;
  review_rationale?: string;
  checklist_completion: number;
  evidence_checklist: Record<string, boolean>;
  target: {
    name: string;
    definition: string;
    positive_class: string;
    eligible_population: string;
    population_notes?: string;
    intended_use: string;
  };
  dataset: {
    source_name: string;
    dataset_name: string;
    dataset_version: string;
    license_name: string;
    access_notes?: string;
    cohort_description: string;
    record_count?: number;
    provenance_status?: string;
    provenance_notes?: string;
  };
  features: FeatureDefinition[];
  schema_version: string;
  model: {
    version: string;
    status: string;
    algorithm_name: string;
    preprocessing_summary: string;
    threshold_value: number | null;
    output_kind: 'score' | 'probability' | 'class';
    probability_calibrated: boolean;
    calibration_summary?: string;
    artifact_uri?: string;
    artifact_sha256?: string;
    trained_at?: string;
    published_at?: string | null;
  };
  evaluations: ModuleEvaluation[];
  evidence_gate?: {
    active: boolean;
    requirements: string[];
    blocking_reason: string;
  };
  limitations: string[];
  ui: {
    public_target_summary: string;
    card_description: string;
    action_label: string;
    unavailable_message: string;
    evidence_gate_explanation?: string;
  };
  extended_evaluation?: {
    train_samples?: number | string;
    val_samples?: number | string;
    test_samples?: number | string;
    split_protocol?: string;
    confusion_matrix?: { tn: number; fp: number; fn: number; tp: number };
    confidence_intervals?: Array<{ label: string; value: string; ci: string }>;
    subgroups?: SubgroupMetric[];
    global_importance?: {
      method_label: string;
      notes: string[];
      items: GlobalImportanceItem[];
    };
  };
}

export interface AuthUser {
  id: string;
  email: string;
  mode: 'supabase' | 'local';
}

export interface FeatureContribution {
  feature_key: string;
  direction: 'increased_model_output' | 'decreased_model_output' | 'neutral';
  contribution: number;
}

export interface PredictionResult {
  domain_key: DomainKey;
  model_version: string;
  target_name: string;
  output: {
    value: number;
    label: string;
    calibrated: boolean;
  };
  values_used: Record<string, number | string>;
  study_comparison?: {
    percent: number;
    band_label: string;
    cohort_label: string;
    sample_count: number;
    target_summary: string;
  } | null;
  explanation: {
    method: string;
    scope: string;
    features: FeatureContribution[];
  };
  lime_explanation: {
    method: string;
    scope: string;
    features: FeatureContribution[];
    error?: string;
  };
  limitations: string[];
}

export interface ReportExtractionResponse {
  candidates: Record<string, number | string>;
  errors: string[];
}
