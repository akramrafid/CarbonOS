'use client';

// How an estimate was made: the two methods and their past error on this history, and the drawer with data, model, doubts
// and tests. The errors are the service's; they are not summed up into one score.
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { formatQuantity, formatMoment } from '../../../../lib/format';
import { Panel, Table } from '../ui';
import { about, shownUnit } from './climateModel';
import { useClimateTexts } from './texts';

const two = (value) => (value === null || value === undefined ? null : value.toFixed(2));
const Code = ({ children }) => <span className="break-all font-mono text-caption">{children}</span>;

/** A limitation in words. `tools`: C, month and activity of useClimateTexts, and the names of the facilities. */
export function limitText({ code, facility_id: facility, activity_type: kind, ...values }, { C, month, activity, names }) {
  return C(`limit.${code}`, { facility: names[facility] || facility || '', activity: kind ? activity(kind) : '', used_to: month(values.used_to), newest: month(values.newest) });
}

export function MethodComparison({ answer }) {
  const { C } = useClimateTexts();
  const { baseline, candidate, decision, backtest } = answer.comparison;
  const u = shownUnit(answer.unit);
  const rows = [[baseline, 'seasonal_naive'], [candidate, 'candidate']].map(([id, label]) => ({ id, label, used: answer.model.id === id, ...backtest[id] }));
  const none = <span className="text-fg-secondary">{C('compare.notMeasured')}</span>;
  return (
    <Panel title={C('compare.title')} description={C(`compare.${decision.reason}`)} data-method-comparison={decision.reason}>
      <Table caption={C('compare.caption')} rows={rows} columns={[
        { key: 'label', label: C('compare.method'), render: (r) => <span className={r.used ? 'font-semibold' : ''}>{C(`compare.${r.label}`)}{r.used && ` (${C('compare.used')})`}</span> },
        { key: 'mae', label: `${C('compare.mae')} (${u})`, align: 'right', render: (r) => <span className="tabular-nums">{about(r.mae, answer.unit) ?? none}</span> },
        { key: 'mase', label: C('compare.mase'), align: 'right', render: (r) => <span className="tabular-nums">{two(r.mase) ?? none}</span> },
        { key: 'bias', label: C('compare.bias'), render: (r) => (r.bias ? C(r.bias > 0 ? 'compare.high' : 'compare.low') : '—') },
        { key: 'n', label: C('compare.tests'), align: 'right', render: (r) => <span className="tabular-nums">{r.n ?? 0}</span> },
      ]} />
      <p className="max-w-prose text-caption text-fg-secondary">{C('compare.note')} {C('compare.maseNote')}</p>
    </Panel>
  );
}

export function MethodDrawer({ answer, names, title, onClose }) {
  const texts = useClimateTexts();
  const { C, language, month, activity } = texts;
  const { data, model, uncertainty, evaluation, limitations } = answer;
  const D = (key, options) => C(`drawer.${key}`, options);
  const known = uncertainty.accounting?.uncertainty_pct;
  return (
    <EvidenceDrawer onClose={onClose} title={C('method')} subtitle={title} data-method-drawer>
      <div className="space-y-6">
        <EvidenceSection title={D('data')}>
          <FactList>
            <Fact label={D('from')}>{month(data.first_month)} – {month(data.last_month)}</Fact>
            <Fact label={D('records')}>{formatQuantity(data.records)}</Fact>
            <Fact wide label={D('origin')}>{D(data.origin)}</Fact>
            <Fact wide label={D('fingerprint')}><Code>{data.sha256}</Code></Fact>
          </FactList>
          <Table caption={D('parts')} narrow rowKey="key" rows={data.parts.map((p) => ({ ...p, key: `${p.facility_id}${p.activity_type}` }))} columns={[
            { key: 'part', label: D('part'), render: (p) => `${activity(p.activity_type)}, ${names[p.facility_id] || p.facility_id}` },
            { key: 'usable_months', label: D('usable'), align: 'right' },
            { key: 'rate', label: D('rate'), align: 'right', render: (p) => (p.kg_per_unit === null || p.kg_per_unit === undefined ? '—' : `${formatQuantity(p.kg_per_unit)} kg CO₂e/${shownUnit(p.unit)}`) },
          ]} />
        </EvidenceSection>
        <EvidenceSection title={D('doubts')}>
          <p className="text-ui text-fg-secondary">{D('doubtsNote')}</p>
          <FactList>
            <Fact wide label={D('doubtModel')}>{D('doubtModelText')}</Fact>
            <Fact wide label={D('doubtAccounting')}>{known ? D('doubtAccountingKnown', { pct: known }) : D('doubtAccountingUnknown')}</Fact>
            <Fact wide label={D('doubtMissing')}>{D(uncertainty.missing_data)}</Fact>
            <Fact wide label={D('doubtScenario')}>{D(uncertainty.scenario)}</Fact>
          </FactList>
        </EvidenceSection>
        <EvidenceSection title={D('limits')}>
          <ul className="list-disc space-y-1.5 pl-5 text-ui text-fg-primary">{limitations.map((l) => <li key={l.code + (l.facility_id || '') + (l.activity_type || '')}>{limitText(l, { ...texts, names })}</li>)}</ul>
        </EvidenceSection>
        <EvidenceSection title={D('tested')}>
          <p className="text-ui text-fg-secondary">{D('testedNote')}</p>
          <Table caption={C('tableOf', { title: D('tested') })} narrow rows={Object.entries(evaluation.public_data).map(([id, d]) => ({ id, ...d }))} columns={[
            { key: 'id', label: D('series'), render: (r) => `${D(r.id)} (${r.metrics.series})` },
            { key: 'better', label: D('betterBy'), align: 'right', render: (r) => <span className="tabular-nums">{two(r.metrics.relative_mae)}</span> },
            { key: 'inside', label: D('inside'), align: 'right', render: (r) => <span className="tabular-nums">{r.coverage.coverage_pct} %</span> },
          ]} />
        </EvidenceSection>
        <EvidenceSection title={D('model')}>
          <FactList>
            <Fact wide label={D('version')}><Code>{model.version}</Code></Fact>
            <Fact wide label={D('class')}>{D(`classes.${model.class}`)}</Fact>
            <Fact wide label={C('review.engine')}><Code>{model.engine_sha256}</Code></Fact>
            <Fact label={D('generated')}>{formatMoment(answer.generated_at, language)}</Fact>
          </FactList>
        </EvidenceSection>
      </div>
    </EvidenceDrawer>
  );
}
