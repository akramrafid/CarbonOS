import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgGet } from '../../../lib/esgApi';
import { Button, Notice, Panel, Table, useAction } from './ui';
import { formatMoment } from '../../../lib/format';

/** Runs the real parser on ten synthetic texts. It says nothing about the accuracy on real bills. */
export default function BenchmarkPanel() {
  const { t, i18n } = useTranslation();
  const B = (key, options) => t(`workspace.benchmarkPage.${key}`, options);
  const [result, setResult] = useState(null);
  const action = useAction();
  const run = async () => {
    setResult(null);
    const response = await action.run(() => esgGet('/api/esg/atlas-benchmark/run'));
    if (response) setResult(response);
  };
  const quantity = (v) => (v.value == null ? B('nothing') : `${v.value} ${v.unit}`);
  return (
    <Panel title={B('title')} description={B('description')} actions={<Button onClick={run} disabled={action.busy}>{B(action.busy ? 'busy' : 'run')}</Button>}>
      <Notice error={action.error} />
      {result && (
        <div className="space-y-3" aria-live="polite">
          <p className="text-ui text-fg-primary">{B('result', { pct: result.metrics.parameter_accuracy_pct, count: result.total_test_cases })}</p>
          <Table caption={B('title')} rows={result.test_results} rowKey="case_id" columns={[
            { key: 'case_id', label: B('case') },
            { key: 'ground_truth', label: B('expected'), align: 'right', render: (r) => quantity(r.ground_truth) },
            { key: 'extracted', label: B('actual'), align: 'right', render: (r) => quantity(r.extracted) },
            { key: 'value_exact_match', label: B('outcome'), render: (r) => B(r.value_exact_match ? 'match' : 'failed') },
            { key: 'raw_snippet', label: B('excerpt') },
          ]} />
          <p className="text-caption text-fg-secondary">{B('ran', { when: formatMoment(result.tested_at, i18n.language), version: result.benchmark_version })}</p>
        </div>
      )}
    </Panel>
  );
}
