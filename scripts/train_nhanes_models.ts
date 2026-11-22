import fs from 'node:fs';
import { readXptFile } from './xptParser.js';

// Deterministic Mulberry32 PRNG
function createRng(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function sigmoid(z: number): number {
  if (z >= 0) return 1 / (1 + Math.exp(-z));
  const e = Math.exp(z);
  return e / (1 + e);
}

/**
 * Newton-Raphson (IRLS) solver for L2-regularized Logistic Regression.
 * Minimizes: (1/n) * sum(-y*log(p) - (1-y)*log(1-p)) + (lambda/2) * ||w||^2
 * (intercept w[0] is unpenalized).
 */
function fitLogisticRegression(
  X: number[][],
  y: number[],
  lambda: number,
  maxIter = 35,
): { intercept: number; coefs: number[] } {
  const n = X.length;
  const d = X[0].length;
  const pDim = d + 1;
  const w = new Float64Array(pDim); // [intercept, w_1..w_d]

  for (let iter = 0; iter < maxIter; iter++) {
    const grad = new Float64Array(pDim);
    const H: number[][] = Array.from({ length: pDim }, () => Array(pDim).fill(0));

    for (let i = 0; i < n; i++) {
      const xi = X[i];
      let z = w[0];
      for (let j = 0; j < d; j++) z += w[j + 1] * xi[j];
      const p = sigmoid(z);
      const err = (p - y[i]) / n;
      const weight = Math.max(p * (1 - p), 1e-9) / n;

      grad[0] += err;
      H[0][0] += weight;
      for (let j = 0; j < d; j++) {
        const xij = xi[j];
        grad[j + 1] += err * xij;
        H[0][j + 1] += weight * xij;
        H[j + 1][0] += weight * xij;
        for (let k = j; k < d; k++) {
          const val = weight * xij * xi[k];
          H[j + 1][k + 1] += val;
          if (k !== j) H[k + 1][j + 1] += val;
        }
      }
    }

    H[0][0] += 1e-8;
    for (let j = 1; j < pDim; j++) {
      grad[j] += lambda * w[j];
      H[j][j] += lambda + 1e-8;
    }

    // Solve H * delta = grad via Gaussian elimination
    const aug = H.map((row, idx) => [...row, grad[idx]]);
    for (let col = 0; col < pDim; col++) {
      let piv = col;
      for (let r = col + 1; r < pDim; r++) {
        if (Math.abs(aug[r][col]) > Math.abs(aug[piv][col])) piv = r;
      }
      [aug[col], aug[piv]] = [aug[piv], aug[col]];
      const diag = aug[col][col];
      if (Math.abs(diag) < 1e-14) continue;
      for (let c = col; c <= pDim; c++) aug[col][c] /= diag;
      for (let r = 0; r < pDim; r++) {
        if (r === col) continue;
        const f = aug[r][col];
        for (let c = col; c <= pDim; c++) aug[r][c] -= f * aug[col][c];
      }
    }

    let maxStep = 0;
    for (let j = 0; j < pDim; j++) {
      const step = aug[j][pDim];
      w[j] -= step;
      if (Math.abs(step) > maxStep) maxStep = Math.abs(step);
    }
    if (maxStep < 1e-7) break;
  }

  return {
    intercept: w[0],
    coefs: Array.from(w.slice(1)),
  };
}

function predictLogits(X: number[][], intercept: number, coefs: number[]): number[] {
  return X.map((xi) => {
    let z = intercept;
    for (let j = 0; j < coefs.length; j++) z += coefs[j] * xi[j];
    return z;
  });
}

function fitPlattScaling(logits: number[], y: number[]): { a: number; b: number } {
  // Fit 1D logistic regression: sigmoid(a * logit + b)
  const X = logits.map((z) => [z]);
  const res = fitLogisticRegression(X, y, 1e-4, 40);
  return { a: res.coefs[0], b: res.intercept };
}

function computeRocAuc(scores: number[], y: number[]): number {
  const pairs = scores.map((s, i) => ({ s, y: y[i] })).sort((a, b) => a.s - b.s);
  let pos = 0;
  let neg = 0;
  for (const p of pairs) {
    if (p.y === 1) pos++;
    else neg++;
  }
  if (pos === 0 || neg === 0) return 0.5;

  let rankSum = 0;
  let i = 0;
  while (i < pairs.length) {
    let j = i;
    while (j + 1 < pairs.length && pairs[j + 1].s === pairs[i].s) j++;
    const avgRank = (i + 1 + (j + 1)) / 2;
    for (let k = i; k <= j; k++) {
      if (pairs[k].y === 1) rankSum += avgRank;
    }
    i = j + 1;
  }
  return (rankSum - (pos * (pos + 1)) / 2) / (pos * neg);
}

function computeMetrics(probs: number[], y: number[], threshold: number) {
  let tp = 0,
    tn = 0,
    fp = 0,
    fn = 0,
    brier = 0;
  for (let i = 0; i < y.length; i++) {
    const p = probs[i];
    const pred = p >= threshold ? 1 : 0;
    const actual = y[i];
    brier += (p - actual) ** 2;
    if (pred === 1 && actual === 1) tp++;
    else if (pred === 0 && actual === 0) tn++;
    else if (pred === 1 && actual === 0) fp++;
    else fn++;
  }
  const n = y.length;
  const accuracy = (tp + tn) / n;
  const precision = tp + fp > 0 ? tp / (tp + fp) : 0;
  const recall = tp + fn > 0 ? tp / (tp + fn) : 0;
  const specificity = tn + fp > 0 ? tn / (tn + fp) : 0;
  const f1 = precision + recall > 0 ? (2 * precision * recall) / (precision + recall) : 0;
  const roc_auc = computeRocAuc(probs, y);
  return {
    n,
    positives: tp + fn,
    negatives: tn + fp,
    confusion_matrix: { tn, fp, fn, tp },
    accuracy,
    precision,
    recall,
    specificity,
    f1,
    roc_auc,
    brier_score: brier / n,
  };
}

function selectThresholdYouden(probs: number[], y: number[]): number {
  let bestT = 0.5;
  let bestJ = -Infinity;
  for (let t = 0.1; t <= 0.85; t += 0.01) {
    const m = computeMetrics(probs, y, t);
    const j = m.recall + m.specificity - 1;
    if (j > bestJ) {
      bestJ = j;
      bestT = Math.round(t * 100) / 100;
    }
  }
  return bestT;
}

function bootstrapCis(probs: number[], y: number[], threshold: number, B = 400) {
  const rng = createRng(12345);
  const n = y.length;
  const aucs: number[] = [];
  const accs: number[] = [];
  const recs: number[] = [];
  const specs: number[] = [];
  const briers: number[] = [];

  for (let b = 0; b < B; b++) {
    const sProbs: number[] = [];
    const sY: number[] = [];
    for (let i = 0; i < n; i++) {
      const idx = Math.floor(rng() * n);
      sProbs.push(probs[idx]);
      sY.push(y[idx]);
    }
    const m = computeMetrics(sProbs, sY, threshold);
    aucs.push(m.roc_auc);
    accs.push(m.accuracy);
    recs.push(m.recall);
    specs.push(m.specificity);
    briers.push(m.brier_score);
  }

  const pct = (arr: number[]) => {
    const sorted = [...arr].sort((a, b) => a - b);
    return [sorted[Math.floor(0.025 * B)], sorted[Math.floor(0.975 * B)]] as [number, number];
  };

  return {
    roc_auc_ci: pct(aucs),
    accuracy_ci: pct(accs),
    recall_ci: pct(recs),
    specificity_ci: pct(specs),
    brier_ci: pct(briers),
  };
}

interface RawRow {
  seqn: number;
  age: number | null;
  sex: number | null; // 0=female, 1=male
  bmi: number | null;
  waist_cm: number | null;
  systolic_bp: number | null;
  hypertension_history: number | null; // 0=no, 1=yes
  general_health: number | null; // 1=Excellent .. 5=Poor
  moderate_min_week: number | null;
  vigorous_min_week: number | null;
  mvpa_min_week: number | null;
  sedentary_min_day: number | null;
  current_smoker: number | null; // 0=no, 1=yes
  alcohol_drinks_week: number | null;
  hours_worked_week: number | null;
  sleep_hours_weekday: number | null;
  hba1c: number | null;
}

function cleanVal(v: number | string | null | undefined, invalidCodes: number[]): number | null {
  if (v === null || v === undefined || typeof v !== 'number' || !Number.isFinite(v)) return null;
  if (invalidCodes.includes(v)) return null;
  return v;
}

function loadCycle(cycle: '2017' | '2021'): RawRow[] {
  const dir = `/tmp/nhanes/${cycle}`;
  const p = cycle === '2017' ? 'P_' : '';
  const s = cycle === '2017' ? '' : '_L';

  const indexBySeqn = (
    file: string,
    cols: string[],
  ): Map<number, Record<string, number | string | null>> => {
    const res = readXptFile(`${dir}/${p}${file}${s}.xpt`, cols);
    const map = new Map<number, Record<string, number | string | null>>();
    for (const r of res.rows) {
      if (typeof r.SEQN === 'number') map.set(r.SEQN, r);
    }
    return map;
  };

  const demo = readXptFile(`${dir}/${p}DEMO${s}.xpt`, ['SEQN', 'RIDAGEYR', 'RIAGENDR']).rows;
  const bmx = indexBySeqn('BMX', ['SEQN', 'BMXBMI', 'BMXWAIST']);
  const ghb = indexBySeqn('GHB', ['SEQN', 'LBXGH']);
  const bpxo = indexBySeqn('BPXO', ['SEQN', 'BPXOSY1', 'BPXOSY2', 'BPXOSY3']);
  const bpq = indexBySeqn('BPQ', ['SEQN', 'BPQ020']);
  const huq = indexBySeqn('HUQ', ['SEQN', 'HUQ010']);
  const smq = indexBySeqn('SMQ', ['SEQN', 'SMQ020', 'SMQ040']);
  const slq = indexBySeqn('SLQ', ['SEQN', 'SLD012']);
  const ocq = indexBySeqn('OCQ', ['SEQN', 'OCD150', 'OCQ180']);
  const alq = indexBySeqn('ALQ', ['SEQN', 'ALQ121', 'ALQ130']);

  const paqCols =
    cycle === '2017'
      ? ['SEQN', 'PAQ650', 'PAQ655', 'PAD660', 'PAQ665', 'PAQ670', 'PAD675', 'PAD680']
      : ['SEQN', 'PAD790Q', 'PAD790U', 'PAD800', 'PAD810Q', 'PAD810U', 'PAD820', 'PAD680'];
  const paq = indexBySeqn('PAQ', paqCols);

  const out: RawRow[] = [];
  for (const d of demo) {
    const seqn = d.SEQN as number;
    const age = cleanVal(d.RIDAGEYR, []);
    const gend = cleanVal(d.RIAGENDR, []);
    if (age === null || age < 18 || (gend !== 1 && gend !== 2)) continue;
    const sex = gend === 1 ? 1 : 0;

    const b = bmx.get(seqn);
    const g = ghb.get(seqn);
    const bp = bpxo.get(seqn);
    const bq = bpq.get(seqn);
    const hq = huq.get(seqn);
    const sm = smq.get(seqn);
    const sl = slq.get(seqn);
    const oc = ocq.get(seqn);
    const al = alq.get(seqn);
    const pq = paq.get(seqn);

    // Mean systolic BP
    let systolic_bp: number | null = null;
    if (bp) {
      const vals = [bp.BPXOSY1, bp.BPXOSY2, bp.BPXOSY3].filter(
        (v): v is number => typeof v === 'number' && Number.isFinite(v) && v >= 60 && v <= 260,
      );
      if (vals.length > 0) {
        systolic_bp = vals.reduce((a, c) => a + c, 0) / vals.length;
      }
    }

    // Hypertension history
    let hypertension_history: number | null = null;
    if (bq) {
      const v = cleanVal(bq.BPQ020, [7, 9]);
      if (v === 1) hypertension_history = 1;
      else if (v === 2) hypertension_history = 0;
    }

    // General health 1..5
    const general_health = hq ? cleanVal(hq.HUQ010, [7, 9]) : null;

    // Smoking: SMQ020=2 -> never (0); SMQ020=1 & SMQ040 in {1,2} -> current (1); SMQ020=1 & SMQ040=3 -> former (0)
    let current_smoker: number | null = null;
    if (sm) {
      const s20 = cleanVal(sm.SMQ020, [7, 9]);
      const s40 = cleanVal(sm.SMQ040, [7, 9]);
      if (s20 === 2) current_smoker = 0;
      else if (s20 === 1 && (s40 === 1 || s40 === 2)) current_smoker = 1;
      else if (s20 === 1 && s40 === 3) current_smoker = 0;
    }

    // Physical activity harmonized to minutes/week
    let moderate_min_week: number | null = null;
    let vigorous_min_week: number | null = null;
    let sedentary_min_day: number | null = null;
    if (pq) {
      const sed = cleanVal(pq.PAD680, [7777, 9999]);
      if (sed !== null && sed >= 0 && sed <= 1440) sedentary_min_day = sed;

      if (cycle === '2017') {
        const vigFlag = cleanVal(pq.PAQ650, [7, 9]);
        if (vigFlag === 2) vigorous_min_week = 0;
        else if (vigFlag === 1) {
          const days = cleanVal(pq.PAQ655, [77, 99]);
          const mins = cleanVal(pq.PAD660, [7777, 9999]);
          if (days !== null && mins !== null) vigorous_min_week = Math.min(2000, days * mins);
        }
        const modFlag = cleanVal(pq.PAQ665, [7, 9]);
        if (modFlag === 2) moderate_min_week = 0;
        else if (modFlag === 1) {
          const days = cleanVal(pq.PAQ670, [77, 99]);
          const mins = cleanVal(pq.PAD675, [7777, 9999]);
          if (days !== null && mins !== null) moderate_min_week = Math.min(2000, days * mins);
        }
      } else {
        const unitToWeek = (u: unknown) =>
          u === 'D' ? 7 : u === 'W' ? 1 : u === 'M' ? 12 / 52 : u === 'Y' ? 1 / 52 : 0;
        const mq = cleanVal(pq.PAD790Q, [7777, 9999]);
        if (mq === 0) moderate_min_week = 0;
        else if (mq !== null) {
          const mins = cleanVal(pq.PAD800, [7777, 9999]);
          const mult = unitToWeek(pq.PAD790U);
          if (mins !== null && mult > 0) moderate_min_week = Math.min(2000, mq * mult * mins);
        }
        const vq = cleanVal(pq.PAD810Q, [7777, 9999]);
        if (vq === 0) vigorous_min_week = 0;
        else if (vq !== null) {
          const mins = cleanVal(pq.PAD820, [7777, 9999]);
          const mult = unitToWeek(pq.PAD810U);
          if (mins !== null && mult > 0) vigorous_min_week = Math.min(2000, vq * mult * mins);
        }
      }
    }

    const mvpa_min_week =
      moderate_min_week !== null && vigorous_min_week !== null
        ? Math.min(2500, moderate_min_week + 2 * vigorous_min_week)
        : null;

    // Sleep hours (SLD012)
    let sleep_hours_weekday: number | null = null;
    if (sl) {
      const sld = cleanVal(sl.SLD012, []);
      if (sld !== null && sld >= 2 && sld <= 16) sleep_hours_weekday = sld;
    }

    // Hours worked per week
    let hours_worked_week: number | null = null;
    if (oc) {
      const status = cleanVal(oc.OCD150, [7, 9]);
      if (status === 3 || status === 4) hours_worked_week = 0;
      else if (status === 1 || status === 2) {
        const hrs = cleanVal(oc.OCQ180, [77777, 99999]);
        if (hrs !== null && hrs >= 0 && hrs <= 120) hours_worked_week = hrs;
      }
    }

    // Alcohol drinks per week (approximate from ALQ121 frequency category + ALQ130 drinks/day)
    let alcohol_drinks_week: number | null = null;
    if (al) {
      const freqCode = cleanVal(al.ALQ121, [77, 99]);
      const perDay = cleanVal(al.ALQ130, [777, 999]);
      const daysPerWeekMap: Record<number, number> = {
        0: 0,
        1: 7,
        2: 5.5,
        3: 3.5,
        4: 2,
        5: 1,
        6: 0.6,
        7: 0.25,
        8: 0.15,
        9: 0.08,
        10: 0.03,
      };
      if (freqCode === 0) alcohol_drinks_week = 0;
      else if (freqCode !== null && freqCode in daysPerWeekMap && perDay !== null) {
        alcohol_drinks_week = Math.min(50, daysPerWeekMap[freqCode] * perDay);
      }
    }

    out.push({
      seqn,
      age,
      sex,
      bmi: b ? cleanVal(b.BMXBMI, []) : null,
      waist_cm: b ? cleanVal(b.BMXWAIST, []) : null,
      systolic_bp,
      hypertension_history,
      general_health,
      moderate_min_week,
      vigorous_min_week,
      mvpa_min_week,
      sedentary_min_day,
      current_smoker,
      alcohol_drinks_week,
      hours_worked_week,
      sleep_hours_weekday,
      hba1c: g ? cleanVal(g.LBXGH, []) : null,
    });
  }

  return out;
}

interface FeatureSpec {
  key: string;
  extract: (r: RawRow) => number | null;
}

function runPipeline(
  name: string,
  devRowsAll: RawRow[],
  extRowsAll: RawRow[],
  targetFn: (r: RawRow) => number | null,
  featureSpecs: FeatureSpec[],
) {
  const filterEligible = (rows: RawRow[]) =>
    rows
      .map((r) => ({ r, y: targetFn(r) }))
      .filter((item): item is { r: RawRow; y: number } => item.y !== null);

  const dev = filterEligible(devRowsAll);
  const ext = filterEligible(extRowsAll);

  // Deterministic stratified 75% train / 25% val split on 2017-2020 (seed 42)
  const rng = createRng(42);
  const shuffle = <T,>(arr: T[]) => {
    const copy = [...arr];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  };
  const posDev = shuffle(dev.filter((d) => d.y === 1));
  const negDev = shuffle(dev.filter((d) => d.y === 0));
  const posSplit = Math.floor(posDev.length * 0.75);
  const negSplit = Math.floor(negDev.length * 0.75);

  const trainItems = shuffle([...posDev.slice(0, posSplit), ...negDev.slice(0, negSplit)]);
  const valItems = shuffle([...posDev.slice(posSplit), ...negDev.slice(negSplit)]);

  const d = featureSpecs.length;
  const extractMatrix = (items: typeof trainItems) =>
    items.map((it) => featureSpecs.map((f) => f.extract(it.r)));

  const rawTrain = extractMatrix(trainItems);
  const rawVal = extractMatrix(valItems);
  const rawExt = extractMatrix(ext);

  const yTrain = trainItems.map((it) => it.y);
  const yVal = valItems.map((it) => it.y);
  const yExt = ext.map((it) => it.y);

  // Fit medians & mean/std strictly on train
  const medians: number[] = [];
  const means: number[] = [];
  const scales: number[] = [];

  for (let j = 0; j < d; j++) {
    const colVals = rawTrain.map((r) => r[j]).filter((v): v is number => v !== null).sort((a, b) => a - b);
    const med = colVals.length > 0 ? colVals[Math.floor(colVals.length / 2)] : 0;
    medians.push(med);
    const imputed = rawTrain.map((r) => (r[j] === null ? med : (r[j] as number)));
    const mean = imputed.reduce((a, b) => a + b, 0) / imputed.length;
    const variance = imputed.reduce((a, b) => a + (b - mean) ** 2, 0) / imputed.length;
    const scale = Math.max(Math.sqrt(variance), 1e-6);
    means.push(mean);
    scales.push(scale);
  }

  const transform = (rawMat: Array<Array<number | null>>): number[][] =>
    rawMat.map((row) =>
      row.map((v, j) => {
        const val = v === null ? medians[j] : v;
        return (val - means[j]) / scales[j];
      }),
    );

  const XTrain = transform(rawTrain);
  const XVal = transform(rawVal);
  const XExt = transform(rawExt);

  // Tune L2 lambda strictly on val ROC-AUC
  let bestLambda = 0.01;
  let bestValAuc = -1;
  let bestModel = { intercept: 0, coefs: Array(d).fill(0) };
  for (const lam of [1e-4, 1e-3, 1e-2, 0.05, 0.1, 0.5, 1.0]) {
    const m = fitLogisticRegression(XTrain, yTrain, lam);
    const valLogits = predictLogits(XVal, m.intercept, m.coefs);
    const auc = computeRocAuc(valLogits, yVal);
    if (auc > bestValAuc) {
      bestValAuc = auc;
      bestLambda = lam;
      bestModel = m;
    }
  }

  // Fit Platt scaling & threshold strictly on val
  const valLogits = predictLogits(XVal, bestModel.intercept, bestModel.coefs);
  const platt = fitPlattScaling(valLogits, yVal);
  const valProbs = valLogits.map((z) => sigmoid(platt.a * z + platt.b));
  const threshold = selectThresholdYouden(valProbs, yVal);

  // Untouched external evaluation on NHANES 2021-2023
  const extLogits = predictLogits(XExt, bestModel.intercept, bestModel.coefs);
  const extProbs = extLogits.map((z) => sigmoid(platt.a * z + platt.b));
  const extMetrics = computeMetrics(extProbs, yExt, threshold);
  const cis = bootstrapCis(extProbs, yExt, threshold, 400);

  // Subgroups on external test
  const subgroupEval = (label: string, pred: (r: RawRow) => boolean) => {
    const idx = ext.map((it, i) => (pred(it.r) ? i : -1)).filter((i) => i >= 0);
    const pSub = idx.map((i) => extProbs[i]);
    const ySub = idx.map((i) => yExt[i]);
    const m = computeMetrics(pSub, ySub, threshold);
    return {
      label,
      sample_count: m.n,
      positives: m.positives,
      accuracy: Number(m.accuracy.toFixed(4)),
      precision: Number(m.precision.toFixed(4)),
      recall: Number(m.recall.toFixed(4)),
      roc_auc: Number(m.roc_auc.toFixed(4)),
    };
  };

  const subgroups = [
    subgroupEval('Recorded Female', (r) => r.sex === 0),
    subgroupEval('Recorded Male', (r) => r.sex === 1),
    subgroupEval('Ages 18–44', (r) => (r.age ?? 0) >= 18 && (r.age ?? 0) <= 44),
    subgroupEval('Ages 45–64', (r) => (r.age ?? 0) >= 45 && (r.age ?? 0) <= 64),
    subgroupEval('Ages 65+', (r) => (r.age ?? 0) >= 65),
  ];

  const sumAbsCoef = bestModel.coefs.reduce((a, b) => a + Math.abs(b), 0) || 1;
  const globalImportance = featureSpecs
    .map((f, idx) => ({
      feature_key: f.key,
      importance: Number((Math.abs(bestModel.coefs[idx]) / sumAbsCoef).toFixed(4)),
      raw_coef: Number(bestModel.coefs[idx].toFixed(4)),
    }))
    .sort((a, b) => b.importance - a.importance);

  const output = {
    name,
    best_lambda: bestLambda,
    train_samples: trainItems.length,
    train_positives: yTrain.filter((v) => v === 1).length,
    val_samples: valItems.length,
    val_positives: yVal.filter((v) => v === 1).length,
    val_auc: Number(bestValAuc.toFixed(4)),
    threshold,
    platt: { a: Number(platt.a.toFixed(6)), b: Number(platt.b.toFixed(6)) },
    intercept: Number(bestModel.intercept.toFixed(6)),
    params: featureSpecs.map((f, idx) => ({
      key: f.key,
      median: Number(medians[idx].toFixed(4)),
      mean: Number(means[idx].toFixed(4)),
      scale: Number(scales[idx].toFixed(4)),
      coef: Number(bestModel.coefs[idx].toFixed(6)),
    })),
    external_2021_2023: {
      ...extMetrics,
      accuracy: Number(extMetrics.accuracy.toFixed(4)),
      precision: Number(extMetrics.precision.toFixed(4)),
      recall: Number(extMetrics.recall.toFixed(4)),
      specificity: Number(extMetrics.specificity.toFixed(4)),
      f1: Number(extMetrics.f1.toFixed(4)),
      roc_auc: Number(extMetrics.roc_auc.toFixed(4)),
      brier_score: Number(extMetrics.brier_score.toFixed(4)),
      cis: {
        roc_auc_ci: cis.roc_auc_ci.map((v) => Number(v.toFixed(4))),
        accuracy_ci: cis.accuracy_ci.map((v) => Number(v.toFixed(4))),
        recall_ci: cis.recall_ci.map((v) => Number(v.toFixed(4))),
        specificity_ci: cis.specificity_ci.map((v) => Number(v.toFixed(4))),
        brier_ci: cis.brier_ci.map((v) => Number(v.toFixed(4))),
      },
      subgroups,
    },
    global_importance: globalImportance,
  };

  console.log(`\n==================== ${name} ====================`);
  console.log(JSON.stringify(output, null, 2));
  return output;
}

const dev2017 = loadCycle('2017');
const ext2021 = loadCycle('2021');
console.log(`Loaded 2017-2020 adults=${dev2017.length}, 2021-2023 adults=${ext2021.length}`);

// 1. Diabetes: Elevated HbA1c (>= 5.7% prediabetes/diabetes threshold) & also >= 6.5% comparison
const diabetesFeatures: FeatureSpec[] = [
  { key: 'age', extract: (r) => r.age },
  { key: 'sex', extract: (r) => r.sex },
  { key: 'bmi', extract: (r) => r.bmi },
  { key: 'waist_cm', extract: (r) => r.waist_cm },
  { key: 'systolic_bp', extract: (r) => r.systolic_bp },
  { key: 'hypertension_history', extract: (r) => r.hypertension_history },
  { key: 'general_health', extract: (r) => r.general_health },
  { key: 'mvpa_min_week', extract: (r) => r.mvpa_min_week !== null ? Math.log1p(r.mvpa_min_week) : null },
  { key: 'current_smoker', extract: (r) => r.current_smoker },
];

const d1 = runPipeline(
  'diabetes_hba1c_5_7',
  dev2017,
  ext2021,
  (r) => (r.hba1c === null ? null : r.hba1c >= 5.7 ? 1 : 0),
  diabetesFeatures,
);

const d2 = runPipeline(
  'diabetes_hba1c_6_5',
  dev2017,
  ext2021,
  (r) => (r.hba1c === null ? null : r.hba1c >= 6.5 ? 1 : 0),
  diabetesFeatures,
);

// 2A. Lifestyle Recommendation A: Poor/Fair Self-Rated General Health (HUQ010 in {4, 5})
const lifestyleGeneralHealthFeatures: FeatureSpec[] = [
  { key: 'age', extract: (r) => r.age },
  { key: 'sex', extract: (r) => r.sex },
  { key: 'bmi', extract: (r) => r.bmi },
  { key: 'sleep_hours_weekday', extract: (r) => r.sleep_hours_weekday },
  { key: 'moderate_min_week', extract: (r) => r.moderate_min_week !== null ? Math.log1p(r.moderate_min_week) : null },
  { key: 'vigorous_min_week', extract: (r) => r.vigorous_min_week !== null ? Math.log1p(r.vigorous_min_week) : null },
  { key: 'sedentary_min_day', extract: (r) => r.sedentary_min_day },
  { key: 'current_smoker', extract: (r) => r.current_smoker },
  { key: 'alcohol_drinks_week', extract: (r) => r.alcohol_drinks_week !== null ? Math.log1p(r.alcohol_drinks_week) : null },
  { key: 'hours_worked_week', extract: (r) => r.hours_worked_week },
];

const l1 = runPipeline(
  'lifestyle_general_health_fair_poor',
  dev2017,
  ext2021,
  (r) => (r.general_health === null ? null : r.general_health >= 4 ? 1 : 0),
  lifestyleGeneralHealthFeatures,
);

// 2B. Lifestyle Recommendation B: Short Weekday Sleep (< 7h) with enriched non-leaky inputs
const lifestyleSleepFeatures: FeatureSpec[] = [
  { key: 'age', extract: (r) => r.age },
  { key: 'sex', extract: (r) => r.sex },
  { key: 'bmi', extract: (r) => r.bmi },
  { key: 'general_health', extract: (r) => r.general_health },
  { key: 'moderate_min_week', extract: (r) => r.moderate_min_week !== null ? Math.log1p(r.moderate_min_week) : null },
  { key: 'vigorous_min_week', extract: (r) => r.vigorous_min_week !== null ? Math.log1p(r.vigorous_min_week) : null },
  { key: 'sedentary_min_day', extract: (r) => r.sedentary_min_day },
  { key: 'current_smoker', extract: (r) => r.current_smoker },
  { key: 'alcohol_drinks_week', extract: (r) => r.alcohol_drinks_week !== null ? Math.log1p(r.alcohol_drinks_week) : null },
  { key: 'hours_worked_week', extract: (r) => r.hours_worked_week },
];

const l2 = runPipeline(
  'lifestyle_sleep_lt_7h',
  dev2017,
  ext2021,
  (r) => (r.sleep_hours_weekday === null ? null : r.sleep_hours_weekday < 7 ? 1 : 0),
  lifestyleSleepFeatures,
);

fs.writeFileSync(
  '/tmp/nhanes/training_results.json',
  JSON.stringify({ d1, d2, l1, l2 }, null, 2),
);
