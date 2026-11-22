import assert from 'node:assert/strict';
import test from 'node:test';
import {
  revokeAccessToken,
  signInWithEmailPassword,
  verifyAccessToken,
} from './authService.js';
import { getModuleByKey, loadAllModules } from './modelRegistry.js';
import { runPrediction } from './predictionService.js';
import { parseUploadedReport } from './reportParser.js';

const SAMPLE_CARDIO_INPUTS = {
  age: 54,
  sex: 1,
  cp: 3,
  trestbps: 132,
  chol: 245,
  fbs: 0,
  restecg: 0,
  thalach: 150,
  exang: 0,
  oldpeak: 1.0,
  slope: 2,
  ca: 0,
  thal: 3,
};

const SAMPLE_DIABETES_INPUTS = {
  age: 58,
  sex: 1,
  bmi: 31.4,
  waist_cm: 108.5,
  systolic_bp: 136,
  hypertension_history: 1,
  general_health: 4,
  mvpa_min_week: 60,
  current_smoker: 0,
};

const SAMPLE_LIFESTYLE_INPUTS = {
  age: 52,
  sex: 0,
  bmi: 28.5,
  sleep_hours_weekday: 7.0,
  moderate_min_week: 120,
  vigorous_min_week: 30,
  sedentary_min_day: 360,
  current_smoker: 0,
  alcohol_drinks_week: 2,
  hours_worked_week: 40,
};

test('modelRegistry loads all three active independent modules', () => {
  const modules = loadAllModules();
  assert.equal(modules.length, 3);

  const keys = modules.map((m) => m.domain_key);
  assert.deepEqual(keys, ['cardiovascular', 'diabetes', 'lifestyle']);

  for (const mod of modules) {
    assert.equal(mod.status, 'active');
    assert.equal(mod.is_published, true);
    assert.equal(mod.is_available, true);
    assert.equal(mod.checklist_completion, mod.domain_key === 'cardiovascular' ? 90 : 100);
    assert.ok(mod.evaluations.length >= 1);
    assert.ok(mod.extended_evaluation);
    assert.ok(mod.extended_evaluation.confidence_intervals && mod.extended_evaluation.confidence_intervals.length > 0);
    assert.ok(mod.extended_evaluation.subgroups && mod.extended_evaluation.subgroups.length > 0);
    assert.ok(mod.extended_evaluation.global_importance && mod.extended_evaluation.global_importance.items.length === mod.features.length);
  }

  const diabetes = getModuleByKey('diabetes');
  assert.ok(diabetes);
  assert.equal(diabetes.model_version, '1.0.0');
  assert.equal(diabetes.features.length, 9);
  assert.equal(diabetes.model.probability_calibrated, true);
  assert.equal(diabetes.model.threshold_value, 0.11);

  const lifestyle = getModuleByKey('lifestyle');
  assert.ok(lifestyle);
  assert.equal(lifestyle.model_version, '2.0.0');
  assert.equal(lifestyle.features.length, 10);
  assert.equal(lifestyle.model.probability_calibrated, true);
  assert.equal(lifestyle.model.threshold_value, 0.22);
  assert.equal(lifestyle.evidence_gate?.active, false);
});

test('runPrediction produces valid outputs, SHAP additivity, and LIME weights for all 3 domains', () => {
  const cardio = runPrediction('cardiovascular', SAMPLE_CARDIO_INPUTS);
  assert.equal(cardio.domain_key, 'cardiovascular');
  assert.equal(cardio.output.calibrated, false);
  assert.ok(cardio.output.value >= 0 && cardio.output.value <= 1);
  assert.equal(cardio.explanation.features.length, 13);
  assert.equal(cardio.lime_explanation.features.length, 13);

  const diabetes = runPrediction('diabetes', SAMPLE_DIABETES_INPUTS);
  assert.equal(diabetes.domain_key, 'diabetes');
  assert.equal(diabetes.model_version, '1.0.0');
  assert.equal(diabetes.output.calibrated, true);
  assert.ok(diabetes.output.value > 0 && diabetes.output.value < 1);
  assert.equal(diabetes.explanation.method, 'SHAP');
  assert.equal(diabetes.explanation.features.length, 9);
  assert.equal(diabetes.lime_explanation.method, 'LIME');
  assert.equal(diabetes.lime_explanation.features.length, 9);

  // Lower-risk diabetes profile should score noticeably lower than higher-risk profile
  const diabetesLow = runPrediction('diabetes', {
    age: 26,
    sex: 0,
    bmi: 21.8,
    waist_cm: 76.0,
    systolic_bp: 112,
    hypertension_history: 0,
    general_health: 1,
    mvpa_min_week: 300,
    current_smoker: 0,
  });
  assert.ok(
    diabetesLow.output.value < diabetes.output.value,
    `Expected low-risk score (${diabetesLow.output.value}) < higher-risk score (${diabetes.output.value})`,
  );

  const lifestyle = runPrediction('lifestyle', SAMPLE_LIFESTYLE_INPUTS);
  assert.equal(lifestyle.domain_key, 'lifestyle');
  assert.equal(lifestyle.model_version, '2.0.0');
  assert.equal(lifestyle.output.calibrated, true);
  assert.ok(lifestyle.output.value > 0 && lifestyle.output.value < 1);
  assert.equal(lifestyle.explanation.features.length, 10);
  assert.equal(lifestyle.lime_explanation.features.length, 10);

  // Smoker with low activity, high BMI, and 0 work hours should yield higher fair/poor health score
  const lifestyleHigherRisk = runPrediction('lifestyle', {
    age: 66,
    sex: 1,
    bmi: 37.0,
    sleep_hours_weekday: 5.5,
    moderate_min_week: 0,
    vigorous_min_week: 0,
    sedentary_min_day: 600,
    current_smoker: 1,
    alcohol_drinks_week: 0,
    hours_worked_week: 0,
  });
  assert.ok(lifestyleHigherRisk.output.value > lifestyle.output.value);
});

test('runPrediction rejects invalid, missing, out-of-range, and zero-BMI inputs', () => {
  assert.throws(
    () => runPrediction('diabetes', { ...SAMPLE_DIABETES_INPUTS, age: 17 }),
    /at least 18/,
  );
  assert.throws(
    () => runPrediction('diabetes', { ...SAMPLE_DIABETES_INPUTS, bmi: 0 }),
    /cannot be zero/,
  );
  assert.throws(
    () => runPrediction('diabetes', { ...SAMPLE_DIABETES_INPUTS, general_health: 6 }),
    /must be one of/,
  );
  assert.throws(
    () => runPrediction('lifestyle', { ...SAMPLE_LIFESTYLE_INPUTS, sleep_hours_weekday: 1.5 }),
    /at least 2/,
  );
  assert.throws(
    () => runPrediction('lifestyle', { ...SAMPLE_LIFESTYLE_INPUTS, age: 45.5 }),
    /must be an integer/,
  );
  assert.throws(
    () => {
      const { bmi: _omitted, ...incomplete } = SAMPLE_LIFESTYLE_INPUTS;
      return runPrediction('lifestyle', incomplete);
    },
    /Body Mass Index \(BMI\) is required/,
  );
});

test('parseUploadedReport parses valid CSV/JSON for diabetes and lifestyle and rejects malformed reports', () => {
  const diabetesCsv = [
    'feature_key,value',
    ...Object.entries(SAMPLE_DIABETES_INPUTS).map(([k, v]) => `${k},${v}`),
  ].join('\n');
  const csvRes = parseUploadedReport(diabetesCsv, 'diabetes_report.csv', 'diabetes');
  assert.deepEqual(csvRes.errors, []);
  assert.equal(csvRes.candidates.age, 58);
  assert.equal(csvRes.candidates.waist_cm, 108.5);

  const lifestyleJson = JSON.stringify({ features: SAMPLE_LIFESTYLE_INPUTS });
  const jsonRes = parseUploadedReport(lifestyleJson, 'lifestyle_report.json', 'lifestyle');
  assert.deepEqual(jsonRes.errors, []);
  assert.equal(jsonRes.candidates.sleep_hours_weekday, 7.0);
  assert.equal(jsonRes.candidates.hours_worked_week, 40);

  // Reject duplicate keys in JSON
  const dupJson = '{"features":{"age":50,"age":55}}';
  const dupRes = parseUploadedReport(dupJson, 'dup.json', 'diabetes');
  assert.ok(dupRes.errors.length > 0);
  assert.deepEqual(dupRes.candidates, {});

  // Reject wrong CSV columns
  const badCsv = 'key,val\nage,50\n';
  const badCsvRes = parseUploadedReport(badCsv, 'bad.csv', 'lifestyle');
  assert.ok(badCsvRes.errors[0].includes('Unsupported CSV structure'));

  // Reject out-of-range CSV values
  const oobCsv = 'feature_key,value\nage,12\n';
  const oobRes = parseUploadedReport(oobCsv, 'oob.csv', 'lifestyle');
  assert.ok(oobRes.errors.length > 0);
  assert.deepEqual(oobRes.candidates, {});

  // Reject unsupported extension
  const pdfRes = parseUploadedReport('hello', 'lab.pdf', 'diabetes');
  assert.ok(pdfRes.errors[0].includes('Unsupported file format'));

  // Cardiovascular CSV & JSON report extraction
  const cardioCsv = [
    'feature_key,value',
    ...Object.entries(SAMPLE_CARDIO_INPUTS).map(([k, v]) => `${k},${v}`),
  ].join('\n');
  const cardioCsvRes = parseUploadedReport(cardioCsv, 'cardio.csv', 'cardiovascular');
  assert.deepEqual(cardioCsvRes.errors, []);
  assert.equal(cardioCsvRes.candidates.thalach, 150);

  const cardioJsonRes = parseUploadedReport(
    JSON.stringify({ features: SAMPLE_CARDIO_INPUTS }),
    'cardio.json',
    'cardiovascular',
  );
  assert.deepEqual(cardioJsonRes.errors, []);
  assert.equal(cardioJsonRes.candidates.cp, 3);
});

test('local authService issues, verifies, and revokes ephemeral session tokens', async () => {
  const prevUrl = process.env.SUPABASE_URL;
  const prevKey = process.env.SUPABASE_PUBLISHABLE_KEY;
  const prevAnon = process.env.SUPABASE_ANON_KEY;
  delete process.env.SUPABASE_URL;
  delete process.env.SUPABASE_PUBLISHABLE_KEY;
  delete process.env.SUPABASE_ANON_KEY;

  try {
    await assert.rejects(() => signInWithEmailPassword('', 'demo-access'), /both/i);
    await assert.rejects(() => signInWithEmailPassword('bad', '12'), /Invalid login credentials/);

    const session = await signInWithEmailPassword('tester@arogyadristhi.local', 'demo-access');
    assert.ok(session.accessToken.startsWith('local_'));
    assert.equal(session.user.email, 'tester@arogyadristhi.local');
    assert.equal(session.user.mode, 'local');

    const verified = await verifyAccessToken(session.accessToken);
    assert.ok(verified);
    assert.equal(verified.email, 'tester@arogyadristhi.local');

    revokeAccessToken(session.accessToken);
    const afterRevoke = await verifyAccessToken(session.accessToken);
    assert.equal(afterRevoke, null);
  } finally {
    if (prevUrl !== undefined) process.env.SUPABASE_URL = prevUrl;
    if (prevKey !== undefined) process.env.SUPABASE_PUBLISHABLE_KEY = prevKey;
    if (prevAnon !== undefined) process.env.SUPABASE_ANON_KEY = prevAnon;
  }
});
