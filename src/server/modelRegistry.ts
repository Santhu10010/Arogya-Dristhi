import fs from 'node:fs';
import path from 'node:path';
import yaml from 'js-yaml';
import type { DomainKey, FeatureDefinition, ModuleDetails } from '../shared/types.js';

const DOMAIN_KEYS: DomainKey[] = ['cardiovascular', 'diabetes', 'lifestyle'];

function getConfigDir(): string {
  const configured = process.env.HEALTHINTEL_MODULE_CONFIG_DIR || 'config/modules';
  return path.isAbsolute(configured) ? configured : path.resolve(process.cwd(), configured);
}

/**
 * Documented global feature importance & extended evaluation metadata derived from
 * the repository's model_cards/*.md and config/modules/*.yaml files.
 */
function getExtendedEvaluation(domainKey: DomainKey): ModuleDetails['extended_evaluation'] {
  if (domainKey === 'cardiovascular') {
    return {
      train_samples: 211,
      val_samples: 31,
      test_samples: 61,
      split_protocol: 'Stratified 70% training (n=211), 10% validation (n=31), 20% held-out test (n=61) with seed 42.',
      confusion_matrix: { tn: 27, fp: 6, fn: 2, tp: 26 },
      confidence_intervals: [
        { label: 'Accuracy 95% CI', value: '0.8689', ci: '[0.7705, 0.9508]' },
        { label: 'Precision 95% CI', value: '0.8125', ci: '[0.6667, 0.9394]' },
        { label: 'Recall / Sensitivity 95% CI', value: '0.9286', ci: '[0.8182, 1.0000]' },
        { label: 'Specificity 95% CI', value: '0.8182', ci: '[0.6667, 0.9375]' },
        { label: 'F1 Score 95% CI', value: '0.8667', ci: '[0.7600, 0.9474]' },
        { label: 'ROC-AUC 95% CI', value: '0.9545', ci: '[0.8902, 0.9935]' },
        { label: 'Brier Score 95% CI', value: '0.0924', ci: '[0.0523, 0.1398]' },
      ],
      subgroups: [
        {
          label: 'Female (Test Set)',
          sample_count: 20,
          accuracy: 0.95,
          precision: 1.0,
          recall: 0.8571,
          roc_auc: 1.0,
        },
        {
          label: 'Male (Test Set)',
          sample_count: 41,
          accuracy: 0.8293,
          precision: 0.7692,
          recall: 0.9524,
          roc_auc: 0.9357,
        },
      ],
      global_importance: {
        method_label: 'Logistic regression standardized coefficient magnitudes (|w_i| across Cleveland training space)',
        notes: [
          'Shows which features were most influential overall across the documented model weights.',
          'Distinguished from local per-prediction SHAP attributions.',
          'Does not imply causality, medical reasoning, or feature ranking for individual predictions.',
        ],
        items: [
          { feature_key: 'ca', display_label: 'Major Vessels Colored by Fluoroscopy', importance: 0.172, raw_value: 1.09 },
          { feature_key: 'thal', display_label: 'Thalassemia', importance: 0.134, raw_value: 0.85 },
          { feature_key: 'cp', display_label: 'Chest Pain Type', importance: 0.129, raw_value: 0.82 },
          { feature_key: 'sex', display_label: 'Biological Sex', importance: 0.104, raw_value: 0.66 },
          { feature_key: 'thalach', display_label: 'Maximum Heart Rate Achieved', importance: 0.092, raw_value: 0.58 },
          { feature_key: 'exang', display_label: 'Exercise Induced Angina', importance: 0.085, raw_value: 0.54 },
          { feature_key: 'oldpeak', display_label: 'ST Depression (Oldpeak)', importance: 0.079, raw_value: 0.50 },
          { feature_key: 'slope', display_label: 'Peak Exercise ST Segment Slope', importance: 0.068, raw_value: 0.43 },
          { feature_key: 'trestbps', display_label: 'Resting Blood Pressure', importance: 0.052, raw_value: 0.33 },
          { feature_key: 'chol', display_label: 'Serum Cholesterol', importance: 0.036, raw_value: 0.23 },
          { feature_key: 'restecg', display_label: 'Resting ECG Results', importance: 0.025, raw_value: 0.16 },
          { feature_key: 'fbs', display_label: 'Fasting Blood Sugar > 120 mg/dl', importance: 0.014, raw_value: 0.09 },
          { feature_key: 'age', display_label: 'Age', importance: 0.010, raw_value: 0.06 },
        ],
      },
    };
  }

  if (domainKey === 'diabetes') {
    return {
      train_samples: 6348,
      val_samples: 2116,
      test_samples: 6002,
      split_protocol:
        'Stratified 75/25 train/val split on NHANES 2017–March 2020 (seed 42); Platt calibration and threshold (0.11) fitted on validation; externally evaluated once on untouched NHANES 2021–2023 (n=6,002).',
      confusion_matrix: { tn: 3163, fp: 2118, fn: 103, tp: 618 },
      confidence_intervals: [
        { label: 'ROC-AUC 95% CI', value: '0.8033', ci: '[0.7903, 0.8189]' },
        { label: 'Accuracy 95% CI', value: '0.6300', ci: '[0.6188, 0.6406]' },
        { label: 'Recall / Sensitivity 95% CI', value: '0.8571', ci: '[0.8329, 0.8826]' },
        { label: 'Specificity 95% CI', value: '0.5989', ci: '[0.5867, 0.6112]' },
        { label: 'Brier Score 95% CI', value: '0.0919', ci: '[0.0871, 0.0970]' },
      ],
      subgroups: [
        {
          label: 'Recorded Female',
          sample_count: 3296,
          accuracy: 0.6511,
          precision: 0.211,
          recall: 0.8343,
          roc_auc: 0.8147,
        },
        {
          label: 'Recorded Male',
          sample_count: 2706,
          accuracy: 0.6042,
          precision: 0.2411,
          recall: 0.8787,
          roc_auc: 0.7865,
        },
        {
          label: 'Ages 18–44',
          sample_count: 2119,
          accuracy: 0.916,
          precision: 0.1707,
          recall: 0.4,
          roc_auc: 0.8466,
        },
        {
          label: 'Ages 45–64',
          sample_count: 1975,
          accuracy: 0.5838,
          precision: 0.2495,
          recall: 0.8312,
          roc_auc: 0.7605,
        },
        {
          label: 'Ages 65+',
          sample_count: 1908,
          accuracy: 0.3601,
          precision: 0.216,
          recall: 0.9738,
          roc_auc: 0.7291,
        },
      ],
      global_importance: {
        method_label:
          'Logistic regression standardized coefficient share (|w_i| / sum|w| across NHANES 2017–2020 training space)',
        notes: [
          'Shows overall standardized feature weights in the NHANES non-laboratory HbA1c model.',
          'Distinguished from local per-prediction SHAP attributions.',
          'Does not imply causality or clinical screening validity outside NHANES.',
        ],
        items: [
          { feature_key: 'age', display_label: 'Age', importance: 0.3156, raw_value: 0.6737 },
          { feature_key: 'general_health', display_label: 'Self-Rated General Health', importance: 0.2266, raw_value: 0.4836 },
          { feature_key: 'waist_cm', display_label: 'Waist Circumference', importance: 0.188, raw_value: 0.4013 },
          { feature_key: 'hypertension_history', display_label: 'Ever Told High Blood Pressure', importance: 0.1305, raw_value: 0.2786 },
          { feature_key: 'sex', display_label: 'Biological Sex', importance: 0.0402, raw_value: 0.0857 },
          { feature_key: 'current_smoker', display_label: 'Current Smoking Status', importance: 0.0368, raw_value: -0.0785 },
          { feature_key: 'systolic_bp', display_label: 'Systolic Blood Pressure', importance: 0.0332, raw_value: 0.071 },
          { feature_key: 'bmi', display_label: 'Body Mass Index (BMI)', importance: 0.016, raw_value: 0.0341 },
          { feature_key: 'mvpa_min_week', display_label: 'Weekly Physical Activity (MVPA)', importance: 0.0132, raw_value: -0.0281 },
        ],
      },
    };
  }

  return {
    train_samples: 7261,
    val_samples: 2422,
    test_samples: 8150,
    split_protocol:
      'Stratified 75/25 train/val split on NHANES 2017–March 2020 (seed 42); Platt calibration and threshold (0.22) fitted on validation; externally evaluated once on untouched NHANES 2021–2023 (n=8,150).',
    confusion_matrix: { tn: 4663, fp: 1926, fn: 550, tp: 1011 },
    confidence_intervals: [
      { label: 'ROC-AUC 95% CI', value: '0.7440', ci: '[0.7307, 0.7575]' },
      { label: 'Accuracy 95% CI', value: '0.6962', ci: '[0.6859, 0.7056]' },
      { label: 'Recall / Sensitivity 95% CI', value: '0.6477', ci: '[0.6232, 0.6701]' },
      { label: 'Specificity 95% CI', value: '0.7077', ci: '[0.6962, 0.7176]' },
      { label: 'Brier Score 95% CI', value: '0.1358', ci: '[0.1310, 0.1404]' },
    ],
    subgroups: [
      {
        label: 'Recorded Female',
        sample_count: 4495,
        accuracy: 0.6848,
        precision: 0.3401,
        recall: 0.6526,
        roc_auc: 0.7412,
      },
      {
        label: 'Recorded Male',
        sample_count: 3655,
        accuracy: 0.7103,
        precision: 0.3498,
        recall: 0.6413,
        roc_auc: 0.7474,
      },
      {
        label: 'Ages 18–44',
        sample_count: 3008,
        accuracy: 0.8278,
        precision: 0.3111,
        recall: 0.3261,
        roc_auc: 0.7296,
      },
      {
        label: 'Ages 45–64',
        sample_count: 2558,
        accuracy: 0.7205,
        precision: 0.4347,
        recall: 0.6383,
        roc_auc: 0.7706,
      },
      {
        label: 'Ages 65+',
        sample_count: 2584,
        accuracy: 0.519,
        precision: 0.3041,
        recall: 0.8593,
        roc_auc: 0.7075,
      },
    ],
    global_importance: {
      method_label:
        'Logistic regression standardized coefficient share (|w_i| / sum|w| across NHANES 2017–2020 training space)',
      notes: [
        'Shows overall standardized feature weights for NHANES Fair/Poor self-rated health.',
        'Weekly work hours = 0 captures retirement/disability confounding as well as work habits.',
        'Does not imply causality or clinical prescriptions.',
      ],
      items: [
        { feature_key: 'hours_worked_week', display_label: 'Weekly Work Hours', importance: 0.2072, raw_value: -0.3313 },
        { feature_key: 'bmi', display_label: 'Body Mass Index (BMI)', importance: 0.149, raw_value: 0.2383 },
        { feature_key: 'moderate_min_week', display_label: 'Moderate Leisure Activity', importance: 0.1481, raw_value: -0.2368 },
        { feature_key: 'vigorous_min_week', display_label: 'Vigorous Leisure Activity', importance: 0.1371, raw_value: -0.2191 },
        { feature_key: 'current_smoker', display_label: 'Current Smoking Status', importance: 0.1196, raw_value: 0.1913 },
        { feature_key: 'age', display_label: 'Age', importance: 0.0937, raw_value: 0.1498 },
        { feature_key: 'sedentary_min_day', display_label: 'Sedentary Time', importance: 0.0509, raw_value: -0.0814 },
        { feature_key: 'alcohol_drinks_week', display_label: 'Alcohol Intake', importance: 0.0348, raw_value: -0.0557 },
        { feature_key: 'sleep_hours_weekday', display_label: 'Usual Weekday Sleep', importance: 0.0324, raw_value: -0.0518 },
        { feature_key: 'sex', display_label: 'Biological Sex', importance: 0.0271, raw_value: 0.0433 },
      ],
    },
  };
}

export function loadAllModules(): ModuleDetails[] {
  const configDir = getConfigDir();
  const modules: ModuleDetails[] = [];

  for (const domainKey of DOMAIN_KEYS) {
    const manifestPath = path.join(configDir, `${domainKey}.yaml`);
    const rawContent = fs.readFileSync(manifestPath, 'utf-8');
    const manifest = yaml.load(rawContent) as Record<string, any>;

    const modelSec = manifest.model || {};
    const releaseSec = manifest.release || {};
    const moduleSec = manifest.module || {};
    const evidenceGate = manifest.evidence_gate;
    const checklist: Record<string, boolean> = releaseSec.evidence_checklist || {};
    const checklistValues = Object.values(checklist);
    const checklistCompletion =
      checklistValues.length > 0
        ? (checklistValues.filter(Boolean).length / checklistValues.length) * 100
        : 0;

    let isPublished =
      modelSec.status === 'published' && releaseSec.latest_review_decision === 'approved';
    if (domainKey === 'lifestyle' && evidenceGate?.active === true) {
      isPublished = false;
    }

    // All published modules that pass their evidence gates run natively in predictionService.ts.
    const isAvailable = isPublished;

    const featuresItems: FeatureDefinition[] = (manifest.features?.items || []).map(
      (item: Record<string, any>) => ({
        feature_key: String(item.feature_key),
        display_label: String(item.display_label),
        data_type: item.data_type || 'category',
        unit: item.unit ?? null,
        required: Boolean(item.required),
        minimum_value: item.minimum_value ?? null,
        maximum_value: item.maximum_value ?? null,
        allowed_values: Array.isArray(item.allowed_values) ? item.allowed_values : [],
        description: String(item.description || ''),
        display_order: Number(item.display_order ?? 0),
      }),
    );

    modules.push({
      domain_key: domainKey,
      display_name: String(moduleSec.display_name || domainKey),
      status: moduleSec.status || 'in_progress',
      is_published: isPublished,
      is_available: isAvailable,
      model_version: modelSec.version ? String(modelSec.version) : null,
      model_status: String(modelSec.status || 'in_progress'),
      release_decision: String(releaseSec.latest_review_decision || 'in_review'),
      review_rationale: releaseSec.review_rationale,
      checklist_completion: checklistCompletion,
      evidence_checklist: checklist,
      target: manifest.target || {},
      dataset: manifest.dataset || {},
      features: featuresItems,
      schema_version: String(manifest.features?.schema_version || '1.0'),
      model: modelSec,
      evaluations: Array.isArray(manifest.evaluations) ? manifest.evaluations : [],
      evidence_gate: evidenceGate,
      limitations: Array.isArray(manifest.limitations) ? manifest.limitations : [],
      ui: manifest.ui || {},
      extended_evaluation: getExtendedEvaluation(domainKey),
    });
  }

  return modules;
}

export function getModuleByKey(domainKey: string): ModuleDetails | undefined {
  return loadAllModules().find((m) => m.domain_key === domainKey);
}
