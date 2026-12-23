'use client';

// How the estimates and the flags have done so far, and what is known about the models. Worked out when the page opens.
// A share is stated only when enough results exist; before that the page gives the count.
import { StatusChip } from '../../../../components/ui/StatusChip';
import { formatMoment, formatQuantity } from '../../../../lib/format';
import { Loading, Notice, Panel, Table, useEsgData } from '../ui';
import { about, shownUnit } from './climateModel';
import { useClimateTexts } from './texts';

const Num = ({ children }) => <span className="whitespace-nowrap tabular-nums">{children}</span>;

export default function ReviewView({ names }) {
  const { C } = useClimateTexts();
  const review = useEsgData('/api/esg/climate/review');
  const models = useEsgData('/api/esg/climate/models');
  return (
    <section aria-label={C('reviewTab')} className="space-y-8">
      <p className="max-w-prose text-ui text-fg-secondary">{C('review.intro')}</p>
      <Loading tall state={review}>{review.data && <Results data={review.data} names={names} />}</Loading>
      <Loading tall state={models}>{models.data && <Models data={models.data} engine={review.data?.engine} />}</Loading>
    </section>
  );
}

function Results({ data, names }) {
  const { C, language, month, activity } = useClimateTexts();
  const R = (key, options) => C(`review.${key}`, options);
  const { coverage, alerts, saved, series } = data;
  const target = (id) => (id.startsWith('activity:') ? activity(id.slice(9)) : C(`t.${id}`));
  const place = (id) => (id ? names[id] || id : C('whole'));
  const whole = (pct) => formatQuantity(Math.round(pct));
  return (
    <>
      <Panel title={R('saved')} data-saved-forecasts>
        {saved.length === 0 ? <p className="text-ui text-fg-secondary">{R('noSaved')}</p> : (
          <Table caption={C('tableOf', { title: R('saved') })} rows={saved} columns={[
            { key: 'target', label: C('target'), render: (s) => <>{target(s.target)}<span className="block text-caption text-fg-secondary">{place(s.facility_id)}, {C('months', { count: s.horizon })}, {formatMoment(s.created_at, language, 'day')}</span></> },
            { key: 'last_month', label: R('madeAfter'), render: (s) => <Num>{month(s.last_month)}</Num> },
            { key: 'inside', label: R('insideRange'), align: 'right', render: (s) => (s.compared ? <Num>{R('of', { inside: s.inside, compared: s.compared })}</Num> : <span className="text-fg-secondary">{R('none')}</span>) },
            { key: 'mae', label: R('averageMiss'), align: 'right', render: (s) => (s.mae === null ? '—' : <Num>{about(s.mae, s.unit)} {shownUnit(s.unit)}</Num>) },
            { key: 'baseline_mae', label: R('simpleMiss'), align: 'right', render: (s) => (s.baseline_mae === null ? '—' : <Num>{about(s.baseline_mae, s.unit)} {shownUnit(s.unit)}</Num>) },
          ]} />)}
        <p className="max-w-prose text-ui text-fg-secondary">{coverage.pct === null ? R('coverageFew', { count: coverage.compared, needed: coverage.needed }) : R('coverage', { pct: whole(coverage.pct), count: coverage.compared })}{' '}
          {alerts.dismissed_pct === null ? R('alarmsFew', { count: alerts.decided, needed: alerts.needed }) : R('alarms', { pct: whole(alerts.dismissed_pct), count: alerts.decided })}</p>
      </Panel>
      <Panel title={R('series')} description={R('seriesNote')}>
        <Table caption={C('tableOf', { title: R('series') })} rowKey="key" rows={series.map((s) => ({ ...s, key: s.facility_id + s.activity_type }))} columns={[
          { key: 'activity_type', label: C('drawer.part'), render: (s) => <>{activity(s.activity_type)}<span className="block text-caption text-fg-secondary">{place(s.facility_id)}</span></> },
          { key: 'last_month', label: R('lastMonth'), render: (s) => (s.last_month ? <><Num>{month(s.last_month)}</Num><span className={`block text-caption ${s.months_old > data.stale_after_months ? 'font-semibold text-status-warning' : 'text-fg-secondary'}`}>{R('age', { count: s.months_old })}</span></> : '—') },
          { key: 'usable_months', label: R('usable'), align: 'right', render: (s) => <Num>{s.usable_months}</Num> },
          { key: 'missing_months', label: R('missing'), align: 'right', render: (s) => <Num>{s.missing_months}</Num> },
          { key: 'change', label: R('change'), align: 'right', render: (s) => (s.change_on_last_year_pct === null ? <span className="text-fg-secondary">{R('tooShort')}</span> : <Num>{s.change_on_last_year_pct > 0 ? '+' : ''}{s.change_on_last_year_pct.toFixed(1)} %</Num>) },
        ]} />
      </Panel>
    </>
  );
}

function Models({ data, engine }) {
  const { C } = useClimateTexts();
  const R = (key, options) => C(`review.${key}`, options);
  const rules = data.anomalies[0];
  const tested = rules.metrics.uci_confirmation;
  return (
    <>
      <Panel title={R('models')} description={R('modelsNote')} data-models>
        <Table caption={C('tableOf', { title: R('models') })} rows={[...data.forecasting, ...data.anomalies]} columns={[
          { key: 'id', label: R('id'), render: (m) => <span className="font-mono text-caption">{m.id}@{m.version}</span> },
          { key: 'class', label: R('state'), render: (m) => C(`drawer.classes.${m.class}`) },
          { key: 'against', label: R('against'), align: 'right', render: (m) => <Num>{m.metrics.uci_confirmation.relative_mae?.toFixed(2) ?? '—'}</Num> },
          { key: 'evidence', label: R('evidence'), render: (m) => <span className="break-all font-mono text-caption text-fg-secondary">{m.evidence.at(-1).split('/').at(-1)}</span> },
        ]} />
        <p className="text-caption text-fg-muted">{R('against')}: {R('public')}.</p>
        {engine && (engine.matches_registry ? <StatusChip tone="success">{R('engineOk')}</StatusChip> : <Notice error={R('engineBad')} />)}
      </Panel>
      <Panel title={R('planted')} description={R('plantedNote')}>
        <ul className="grid gap-x-10 gap-y-3 sm:grid-cols-2" data-planted>
          {Object.entries(tested.planted_found_pct).map(([id, pct]) => (
            <li key={id} className="text-ui">
              <p className="flex justify-between gap-4"><span className="text-fg-primary">{R(`fault.${id.replace('.', '_')}`)}</span><span className="tabular-nums font-semibold text-fg-primary">{formatQuantity(pct)} %</span></p>
              <span aria-hidden="true" className="mt-1 block h-1.5 rounded-sm bg-bg-muted"><span className="block h-full rounded-sm bg-accent" style={{ width: `${pct}%` }} /></span>
            </li>))}
        </ul>
        <p className="max-w-prose text-caption text-fg-secondary">{R('quiet', { rate: tested.flags_per_customer_year })}</p>
      </Panel>
    </>
  );
}
