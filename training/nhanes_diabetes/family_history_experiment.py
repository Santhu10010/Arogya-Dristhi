"""Exploratory family-history comparison within 2017–2020 only."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from train import EXTERNAL, FEATURES, RAW_ROOT, SEED, build_cohort
import pandas as pd


def main():
    path = RAW_ROOT / EXTERNAL.directory / 'P_MCQ.XPT'
    url = 'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_MCQ.XPT'
    if not path.exists():
        with urlopen(url, timeout=60) as response:
            content = response.read()
        path.write_bytes(content)
    data = build_cohort(EXTERNAL)
    source = pd.read_sas(path, format='xport', encoding='utf-8')
    column = next(c for c in source.columns if c.upper() == 'MCQ300C')
    data = data.merge(source[['SEQN', column]], on='SEQN', how='left', validate='one_to_one')
    data['family_history'] = data[column].map({1.0: 1, 2.0: 0})
    y = data.target
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    results = {}
    for name, features in [('base', FEATURES), ('plus_family_history', FEATURES + ['family_history'])]:
        model = make_pipeline(SimpleImputer(strategy='median', add_indicator=True), StandardScaler(), LogisticRegression(C=.1, max_iter=2000, random_state=SEED))
        scores = cross_val_predict(model, data[features], y, cv=cv, method='predict_proba')[:, 1]
        results[name] = {'roc_auc': float(roc_auc_score(y, scores)), 'average_precision': float(average_precision_score(y, scores))}
    report = {'status':'exploratory_previously_inspected_cycle', 'source_url':url, 'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(), 'records':len(data), 'positive_cases':int(y.sum()), 'family_history_missing':int(data.family_history.isna().sum()), 'results':results, 'limitations':['unweighted', 'no untouched validation', 'family-history question absent from 2021–2023', 'missing family history is imputed and may affect generalizability']}
    (Path(__file__).resolve().parent/'family_history_results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
