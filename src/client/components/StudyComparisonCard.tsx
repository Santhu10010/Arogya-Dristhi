import { Card } from './UiPrimitives';
import type { FeatureDefinition, PredictionResult } from '../../shared/types';

export function StudyComparisonCard({
  result,
  features,
}: {
  result: PredictionResult;
  features: ReadonlyMap<string, FeatureDefinition>;
}) {
  const comparison = result.study_comparison;
  const influences = result.explanation.features
    .filter((item) => item.direction !== 'neutral' && item.contribution !== 0)
    .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
    .slice(0, 3);

  return (
    <Card>
      <div className="space-y-3">
        <h3 className="text-[20px] font-semibold m-0">
          {comparison?.band_label ?? 'Study comparison unavailable'}
        </h3>
        {comparison && (
          <>
            <p className="text-[42px] font-bold font-mono-code tabular-nums leading-[1.08] m-0" style={{ color: 'var(--ad-primary)' }}>
              {comparison.percent}%
            </p>
            <p className="text-[14px] leading-relaxed m-0">
              Approximate share of model scores at or below this result in the {comparison.cohort_label}
              {' '}({comparison.sample_count.toLocaleString()} records).
            </p>
          </>
        )}
        <p className="text-[14px] leading-relaxed m-0">
          <strong>What the model studied</strong>
          <br />
          {comparison?.target_summary ?? result.target_name}
        </p>
        {influences.length > 0 && (
          <div className="text-[14px] leading-relaxed">
            <strong>What influenced this result</strong>
            <ul className="mt-1 mb-0 pl-5">
              {influences.map((item) => (
                <li key={item.feature_key}>
                  {features.get(item.feature_key)?.display_label ?? item.feature_key} pushed the model score{' '}
                  {item.direction === 'increased_model_output' ? 'higher' : 'lower'}.
                </li>
              ))}
            </ul>
          </div>
        )}
        <p className="text-[13px] leading-relaxed m-0" style={{ color: 'var(--ad-muted)' }}>
          This is a comparison of model outputs. It does not estimate your chance of having or developing a condition.
        </p>
        <details className="text-[13px]">
          <summary className="font-semibold cursor-pointer">Technical details</summary>
          <p className="mt-2 mb-0">Experimental model score: {result.output.value.toFixed(4)}.</p>
          {comparison && (
            <p className="my-1">The comparison uses scores grouped in steps of 0.001 and rounds the percentage to a whole number.</p>
          )}
        </details>
      </div>
    </Card>
  );
}
