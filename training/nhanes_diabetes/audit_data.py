"""Summarize missing predictors in eligible development records only."""
import json

from train import DEVELOPMENT, FEATURES, _read, build_cohort


def main():
    data = build_cohort(DEVELOPMENT)
    demo = _read(DEVELOPMENT, 'DEMO')
    flow = {'demographics_records': len(demo)}
    cohort = demo.loc[demo.RIDAGEYR >= 18, ['SEQN']]
    flow['adults'] = len(cohort)
    for name in ('BMX', 'BPXO', 'SMQ', 'DIQ', 'GHB', 'GLU'):
        source = _read(DEVELOPMENT, name)
        if source.SEQN.duplicated().any():
            raise ValueError(f'{name} contains duplicated participant identifiers')
        cohort = cohort.merge(source[['SEQN']], on='SEQN', how='inner', validate='one_to_one')
        flow[f'after_{name.lower()}_file_join'] = len(cohort)
    flow['final_eligible_after_label_and_smoking_filters'] = len(data)
    result = {
        "cohort": DEVELOPMENT.directory,
        "records": len(data),
        "positive_cases": int(data.target.sum()),
        "participant_flow": flow,
        "predictor_missing_counts": data[FEATURES].isna().sum().astype(int).to_dict(),
        "any_predictor_missing": int(data[FEATURES].isna().any(axis=1).sum()),
        "note": "Unweighted counts, sequential inner joins, and aggregate final exclusions; not a survey estimate.",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
