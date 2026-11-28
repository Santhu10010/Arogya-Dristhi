"""Exploratory BRFSS 2021+2022 training; 2023 was previously used elsewhere."""
import json
import hashlib
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, average_precision_score, brier_score_loss, confusion_matrix, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from older_years import FEATURES, ROOT, obtain, prepare


def evaluate(y, scores):
    pred = scores >= .5
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {'roc_auc':float(roc_auc_score(y,scores)), 'average_precision':float(average_precision_score(y,scores)), 'accuracy':float(accuracy_score(y,pred)), 'precision':float(precision_score(y,pred,zero_division=0)), 'recall':float(recall_score(y,pred,zero_division=0)), 'specificity':float(tn/(tn+fp)), 'brier_score':float(brier_score_loss(y,scores)), 'confusion_matrix':{'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)}}


def main():
    frames=[]
    sources={}
    for year in (2021, 2022, 2023):
        raw, source = obtain(year)
        x, y = prepare(raw)
        frames.append((x.reset_index(drop=True), y.reset_index(drop=True)))
        sources[str(year)] = source
        print(f'Prepared {year}: {len(y)} rows', flush=True)
        del raw
    x_dev = pd.concat([frames[0][0], frames[1][0]], ignore_index=True)
    y_dev = pd.concat([frames[0][1], frames[1][1]], ignore_index=True)
    x_train, x_val, y_train, y_val = train_test_split(x_dev, y_dev, test_size=.2, stratify=y_dev, random_state=42)
    specs = {'logistic':make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, max_iter=1000, random_state=42)), 'gradient_boost':Pipeline([('imputer', SimpleImputer(strategy='median')), ('classifier', HistGradientBoostingClassifier(max_iter=200, max_leaf_nodes=15, min_samples_leaf=100, l2_regularization=1, random_state=42))])}
    validation={}
    for name, model in specs.items():
        model.fit(x_train, y_train)
        validation[name]=evaluate(y_val, model.predict_proba(x_val)[:,1])
        print(name, validation[name], flush=True)
    selected=max(validation, key=lambda k:validation[k]['roc_auc'])
    model=specs[selected]
    model.fit(x_dev,y_dev)
    x_test,y_test=frames[2]
    result=evaluate(y_test,model.predict_proba(x_test)[:,1])
    report={'status':'exploratory_2023_previously_used_in_model_development', 'target':'self-reported clinician-diagnosed diabetes at interview', 'training_years':[2021,2022], 'test_year':2023, 'training_rows':len(y_dev), 'test_rows':len(y_test), 'test_positives':int(y_test.sum()), 'features':FEATURES, 'selection':'highest validation ROC-AUC from two prespecified candidates', 'seed':42, 'threshold':.5, 'validation':validation, 'selected':selected, 'test':result, 'sources':sources, 'limitations':['2023 was used for the active model and is not pristine for this project', 'unweighted, no survey-design uncertainty', 'target is reported prior diagnosis, not undiagnosed disease or future risk', 'no personal risk or clinical recommendation']}
    if selected != 'gradient_boost':
        raise RuntimeError('Selected estimator changed; do not promote an unexpected model.')
    artifact_dir = ROOT / 'artifacts' / 'diabetes_brfss' / 'v0.3.0_experimental'
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact = artifact_dir / 'model_pipeline.joblib'
    if artifact.exists():
        raise FileExistsError('Artifact already exists; use a new version rather than overwrite.')
    joblib.dump(model, artifact)
    report['artifact_sha256'] = hashlib.sha256(artifact.read_bytes()).hexdigest()
    background = x_dev.sample(n=200, random_state=42)
    report['train_features_sample'] = background.astype(object).where(background.notna(), None).to_dict(orient='records')
    (artifact_dir/'evaluation_report.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    (Path(__file__).parent/'pooled_years_results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':
    main()
