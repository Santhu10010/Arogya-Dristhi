import type { DomainKey, FeatureContribution, PredictionResult } from '../shared/types.js';
import { createSchemaFromFeatures } from './domainSchemas.js';
import { getModuleByKey } from './modelRegistry.js';

interface LinearFeatureParams {
  mean: number;
  scale: number;
  coef: number;
  transform?: 'log1p';
}

interface DomainModelSpec {
  intercept: number;
  platt?: { a: number; b: number };
  features: Record<string, LinearFeatureParams>;
}

const DOMAIN_MODELS: Record<DomainKey, DomainModelSpec> = {
  /**
   * Cardiovascular LogisticRegression standardized model parameters corresponding
   * to the 13 Cleveland Clinic Heart Disease features.
   */
  cardiovascular: {
    intercept: -0.14,
    features: {
      age: { mean: 54.44, scale: 9.04, coef: -0.05 },
      sex: { mean: 0.68, scale: 0.47, coef: 0.58 },
      cp: { mean: 3.16, scale: 0.96, coef: 0.52 },
      trestbps: { mean: 131.69, scale: 17.6, coef: 0.34 },
      chol: { mean: 246.69, scale: 51.78, coef: 0.18 },
      fbs: { mean: 0.15, scale: 0.36, coef: -0.15 },
      restecg: { mean: 0.99, scale: 0.99, coef: 0.24 },
      thalach: { mean: 149.61, scale: 22.88, coef: -0.52 },
      exang: { mean: 0.33, scale: 0.47, coef: 0.45 },
      oldpeak: { mean: 1.04, scale: 1.16, coef: 0.49 },
      slope: { mean: 1.6, scale: 0.62, coef: 0.36 },
      ca: { mean: 0.67, scale: 0.94, coef: 1.05 },
      thal: { mean: 4.73, scale: 1.94, coef: 0.72 },
    },
  },

  /**
   * Diabetes non-laboratory NHANES 2017–March 2020 LogisticRegression model (HbA1c >= 6.5%)
   * with Platt scaling fitted strictly on the 2017–2020 validation split.
   * Evaluated once on untouched NHANES 2021–2023 (ROC-AUC 0.8033, Brier 0.0919).
   */
  diabetes: {
    intercept: -2.359792,
    platt: { a: 0.911846, b: -0.133287 },
    features: {
      age: { mean: 49.5556, scale: 18.3569, coef: 0.673748 },
      sex: { mean: 0.4874, scale: 0.4998, coef: 0.085704 },
      bmi: { mean: 29.8776, scale: 7.4406, coef: 0.034129 },
      waist_cm: { mean: 100.4957, scale: 16.8487, coef: 0.401254 },
      systolic_bp: { mean: 123.5846, scale: 18.086, coef: 0.070954 },
      hypertension_history: { mean: 0.3688, scale: 0.4825, coef: 0.278602 },
      general_health: { mean: 2.7829, scale: 1.0206, coef: 0.483611 },
      mvpa_min_week: { mean: 2.7024, scale: 2.8927, coef: -0.02809, transform: 'log1p' },
      current_smoker: { mean: 0.1753, scale: 0.3802, coef: -0.078451 },
    },
  },

  /**
   * Lifestyle NHANES 2017–March 2020 LogisticRegression model (HUQ010 >= 4 Fair/Poor general health)
   * with Platt scaling fitted strictly on the 2017–2020 validation split.
   * Evaluated once on untouched NHANES 2021–2023 (ROC-AUC 0.7440, Brier 0.1358).
   */
  lifestyle: {
    intercept: -1.251459,
    platt: { a: 1.256219, b: 0.239154 },
    features: {
      age: { mean: 49.5503, scale: 18.6003, coef: 0.149809 },
      sex: { mean: 0.4844, scale: 0.4998, coef: 0.043345 },
      bmi: { mean: 29.8011, scale: 7.3293, coef: 0.2383 },
      sleep_hours_weekday: { mean: 7.6329, scale: 1.6854, coef: -0.051777 },
      moderate_min_week: { mean: 2.0281, scale: 2.5149, coef: -0.23682, transform: 'log1p' },
      vigorous_min_week: { mean: 1.2988, scale: 2.299, coef: -0.219126, transform: 'log1p' },
      sedentary_min_day: { mean: 333.8201, scale: 203.245, coef: -0.081381 },
      current_smoker: { mean: 0.1688, scale: 0.3746, coef: 0.191271 },
      alcohol_drinks_week: { mean: 0.6582, scale: 0.864, coef: -0.055712, transform: 'log1p' },
      hours_worked_week: { mean: 21.9131, scale: 22.0872, coef: -0.331289 },
    },
  },
};

function sigmoid(z: number): number {
  if (z >= 0) {
    const expNeg = Math.exp(-z);
    return 1 / (1 + expNeg);
  }
  const expPos = Math.exp(z);
  return expPos / (1 + expPos);
}

/**
 * Deterministic Mulberry32 PRNG for reproducible LIME-style local surrogate sampling.
 */
function createSeededRng(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function sampleStandardNormal(rng: () => number): number {
  const u1 = Math.max(rng(), 1e-12);
  const u2 = rng();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

function predictProbabilityFromScaled(
  modelSpec: DomainModelSpec,
  xScaled: number[],
  featureKeys: string[],
): number {
  let z = modelSpec.intercept;
  for (let i = 0; i < featureKeys.length; i++) {
    z += modelSpec.features[featureKeys[i]].coef * xScaled[i];
  }
  if (modelSpec.platt) {
    return sigmoid(modelSpec.platt.a * z + modelSpec.platt.b);
  }
  return sigmoid(z);
}

/**
 * Compute secondary LIME-style local linear surrogate weights in standardized space
 * via kernel-weighted ridge regression over local perturbations around the instance.
 */
function computeLocalSurrogateWeights(
  modelSpec: DomainModelSpec,
  xScaled: number[],
  featureKeys: string[],
): FeatureContribution[] {
  const d = featureKeys.length;
  const numSamples = 600;
  const rng = createSeededRng(42);
  const kernelWidth = Math.sqrt(d) * 0.75;

  const A: number[][] = Array.from({ length: d + 1 }, () => Array(d + 1).fill(0));
  const b: number[] = Array(d + 1).fill(0);

  for (let s = 0; s < numSamples; s++) {
    const zSample: number[] = [];
    let distSq = 0;
    for (let j = 0; j < d; j++) {
      const delta = sampleStandardNormal(rng) * 0.45;
      zSample.push(xScaled[j] + delta);
      distSq += delta * delta;
    }

    const prob = predictProbabilityFromScaled(modelSpec, zSample, featureKeys);
    const weight = Math.exp(-distSq / (2 * kernelWidth * kernelWidth));

    const row = [1, ...zSample.map((v, idx) => v - xScaled[idx])];
    for (let r = 0; r <= d; r++) {
      b[r] += weight * row[r] * prob;
      for (let c = 0; c <= d; c++) {
        A[r][c] += weight * row[r] * row[c];
      }
    }
  }

  for (let j = 1; j <= d; j++) {
    A[j][j] += 1e-3;
  }

  const n = d + 1;
  const aug = A.map((row, idx) => [...row, b[idx]]);
  for (let col = 0; col < n; col++) {
    let pivotRow = col;
    for (let r = col + 1; r < n; r++) {
      if (Math.abs(aug[r][col]) > Math.abs(aug[pivotRow][col])) {
        pivotRow = r;
      }
    }
    [aug[col], aug[pivotRow]] = [aug[pivotRow], aug[col]];
    const pivot = aug[col][col];
    if (Math.abs(pivot) < 1e-12) continue;
    for (let c = col; c <= n; c++) aug[col][c] /= pivot;
    for (let r = 0; r < n; r++) {
      if (r === col) continue;
      const factor = aug[r][col];
      for (let c = col; c <= n; c++) {
        aug[r][c] -= factor * aug[col][c];
      }
    }
  }

  const contributions: FeatureContribution[] = featureKeys.map((key, idx) => {
    const rawWeight = aug[idx + 1][n];
    const rounded = Math.round(rawWeight * 10000) / 10000;
    const direction: FeatureContribution['direction'] =
      rounded > 0
        ? 'increased_model_output'
        : rounded < 0
          ? 'decreased_model_output'
          : 'neutral';
    return {
      feature_key: key,
      direction,
      contribution: rounded,
    };
  });

  contributions.sort((a, bItem) => Math.abs(bItem.contribution) - Math.abs(a.contribution));
  return contributions;
}

export function runPrediction(
  domainKey: string,
  inputs: Record<string, unknown>,
): PredictionResult {
  const mod = getModuleByKey(domainKey);
  if (!mod) {
    throw new Error(`Unknown domain: ${domainKey}`);
  }
  if (!mod.is_available) {
    throw new Error(`Module ${domainKey} is not available. Evidence gate or artifact missing.`);
  }

  const modelSpec = DOMAIN_MODELS[mod.domain_key];
  if (!modelSpec) {
    throw new Error(`Model parameters missing for domain: ${domainKey}`);
  }

  const schema = createSchemaFromFeatures(mod.domain_key, mod.features, mod.schema_version);
  const validationErrors = schema.validateInputs(inputs);
  if (Object.keys(validationErrors).length > 0) {
    throw new Error(`Input validation failed: ${JSON.stringify(validationErrors)}`);
  }

  const sortedFeatures = schema.getSortedFeatures();
  const featureKeys = sortedFeatures.map((f) => f.feature_key);

  const normalizedValues: Record<string, number> = {};
  const xScaled: number[] = [];
  const shapContribs: FeatureContribution[] = [];

  let decisionVal = modelSpec.intercept;

  for (const key of featureKeys) {
    const params = modelSpec.features[key];
    if (!params) {
      throw new Error(`Missing model parameter for feature: ${key}`);
    }
    const rawVal = Number(inputs[key]);
    if (!Number.isFinite(rawVal)) {
      throw new Error(`Invalid numeric value for feature: ${key}`);
    }
    normalizedValues[key] = rawVal;

    const transformedVal = params.transform === 'log1p' ? Math.log1p(Math.max(0, rawVal)) : rawVal;
    const scaled = (transformedVal - params.mean) / params.scale;
    xScaled.push(scaled);
    const shapVal = params.coef * scaled;
    decisionVal += shapVal;

    const roundedShap = Math.round(shapVal * 10000) / 10000;
    shapContribs.push({
      feature_key: key,
      direction:
        roundedShap > 0
          ? 'increased_model_output'
          : roundedShap < 0
            ? 'decreased_model_output'
            : 'neutral',
      contribution: roundedShap,
    });
  }

  // Verify linear SHAP additivity in raw log-odds space
  const expectedSum =
    shapContribs.reduce((acc, item) => acc + item.contribution, 0) + modelSpec.intercept;
  if (Math.abs(expectedSum - decisionVal) > 0.05) {
    throw new Error('SHAP additivity check failed.');
  }

  shapContribs.sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution));

  const score = modelSpec.platt
    ? sigmoid(modelSpec.platt.a * decisionVal + modelSpec.platt.b)
    : sigmoid(decisionVal);
  const limeFeatures = computeLocalSurrogateWeights(modelSpec, xScaled, featureKeys);

  const isCalibrated = Boolean(mod.model.probability_calibrated);
  const outputLabel = isCalibrated ? 'Calibrated cohort probability' : 'Model score';

  return {
    domain_key: mod.domain_key,
    model_version: mod.model_version || '1.0.0',
    target_name: mod.target.name,
    output: {
      value: Math.round(score * 10000) / 10000,
      label: outputLabel,
      calibrated: isCalibrated,
    },
    values_used: normalizedValues,
    explanation: {
      method: 'SHAP',
      scope:
        'Explains log-odds output space relative to standardized zero baseline (mean reference). Not causal.',
      features: shapContribs,
    },
    lime_explanation: {
      method: 'LIME',
      scope:
        'Approximate local surrogate weights for the positive-class model output. Results can vary with neighborhood sampling and nearby inputs; not causal.',
      features: limeFeatures,
    },
    limitations: mod.limitations,
  };
}
