'use client';

// One figure, one place, one distance: what was approved, what may come, and how far off that may be. Where the history
// cannot carry a forecast, the page says why and shows no number.
import { useState } from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import { sectionHref } from '../../../../config/workspaceSections';
import { FilterBar } from '../../../../components/ui/FilterBar';
import { MetricValue } from '../../../../components/ui/Metric';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { EmptyState, ErrorState, LoadingState, OfflineState } from '../../../../components/ui/States';
import { TimeChart } from '../../../../components/ui/charts/TimeChart';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Notice, Select, Table, keepInAddress, useAction, useEsgData } from '../ui';
import { HORIZONS, SCOPE_TARGETS, about, forecastRows, recorded, shownUnit } from './climateModel';
import { MethodComparison, MethodDrawer, limitText } from './ForecastDetails';
import { useClimateTexts } from './texts';

const pathOf = (target, horizon, facility) => `/api/esg/climate/forecast?${new URLSearchParams({ target, horizon, ...(facility ? { facility_id: facility } : {}) })}`;
const scopeOf = (target, types) => (target.startsWith('scope') ? Number(target[5]) : Number(String((types?.inventory || []).find((x) => `activity:${x.activity_type}` === target)?.scope ?? '').replace(/\D/g, '')) || 2);

export default function ForecastView({ can, facilities, names, types }) {
  const { t, C, month, activity } = useClimateTexts();
  const params = useSearchParams();
  const [target, setTarget] = useState(params.get('target') || SCOPE_TARGETS[0]);
  const [horizon, setHorizon] = useState(HORIZONS.includes(Number(params.get('months'))) ? Number(params.get('months')) : 6);
  // null: nobody has chosen a place. Then a facility with a complete history stands in, and the page says so.
  const [facility, setFacility] = useState(facilities.find((f) => f.id === params.get('facility'))?.id ?? null);
  const [method, setMethod] = useState(false);
  const save = useAction();
  const whole = useEsgData(facility === null ? pathOf(target, horizon) : null);
  const suggested = facility === null ? whole.data?.suggested_facility_id : null;
  const chosen = useEsgData(facility !== null || suggested ? pathOf(target, horizon, facility ?? suggested) : null);
  const state = facility !== null || suggested ? chosen : whole;
  const [answer, setAnswer] = useState(null); // stays, dimmed, while the next one is on its way
  if (state.data && state.data !== answer) setAnswer(state.data);

  const pick = (key, set) => (value) => { set(value); save.run(async () => {}); keepInAddress(key, value); };
  const pickTarget = pick('target', setTarget);
  const pickHorizon = pick('months', setHorizon);
  const pickFacility = pick('facility', setFacility);
  const targetName = (id) => (id.startsWith('activity:') ? activity(id.slice(9)) : C(`t.${id}`));
  const kinds = [...new Set([...(answer?.available || []), ...(target.startsWith('activity:') ? [target.slice(9)] : [])])];
  const keep = async () => {
    const body = { target, horizon, facility_id: answer.facility_id, data_sha256: answer.data.sha256 };
    if (await save.run(() => esgSend('POST', '/api/esg/climate/forecasts', body), C('savedDone'))) state.reload();
  };
  const place = answer?.facility_id ? names[answer.facility_id] || answer.facility_id : C('whole');

  return (
    <section aria-label={C('forecastTab')} className="space-y-6">
      <FilterBar label={C('filters')}>
        <Select label={C('target')} value={target} onChange={(e) => pickTarget(e.target.value)}
          options={[...SCOPE_TARGETS, ...kinds.map((k) => `activity:${k}`)].map((id) => [id, targetName(id)])} />
        <Select label={C('facility')} value={facility ?? suggested ?? ''} onChange={(e) => pickFacility(e.target.value)}
          options={[['', C('whole')], ...facilities.map((f) => [f.id, f.name])]} />
        <Select label={C('horizon')} value={horizon} onChange={(e) => pickHorizon(Number(e.target.value))} options={HORIZONS.map((h) => [h, C('months', { count: h })])} />
      </FilterBar>
      {suggested && answer?.facility_id === suggested && (
        <p className="max-w-prose text-ui text-fg-secondary" data-suggested>{C('suggested', { facility: names[suggested] || suggested })}{' '}
          <Button variant="link" onClick={() => pickFacility('')}>{C('showWhole')}</Button></p>
      )}
      {state.error ? (state.offline ? <OfflineState onRetry={state.reload} /> : <ErrorState message={state.error} onRetry={state.reload} />)
        : !answer ? <LoadingState label={C('loading')} rows={8} /> : (
          <div aria-busy={state.data !== answer} className={`space-y-8 transition-opacity duration-fast ${state.data === answer ? '' : 'opacity-50'}`} data-forecast={answer.status}>
            {answer.status === 'FORECAST'
              ? <Answer {...{ answer, place, targetName, onMethod: () => setMethod(true), onSave: can.write ? keep : null, save, names }} />
              : <Declined {...{ answer, names, onShow: pickFacility }} />}
            <HistoryChart answer={answer} title={C('chart.title', { target: targetName(answer.target), place })} scope={scopeOf(answer.target, types)} />
            {answer.status === 'FORECAST' && <MethodComparison answer={answer} />}
          </div>
        )}
      {method && <MethodDrawer answer={answer} names={names} title={`${targetName(answer.target)}, ${place}`} onClose={() => setMethod(false)} />}
      <span className="sr-only" role="status">{state.data === answer && answer ? `${t('workspace.common.activity')}: ${targetName(answer.target)}, ${place}, ${month(answer.data.last_month)}` : ''}</span>
    </section>
  );
}

/** The next month in large figures, always with its range, its age and what it may not be used for. */
function Answer({ answer, place, onMethod, onSave, save, names }) {
  const { C, month, activity } = useClimateTexts();
  const { unit, points: [next], data } = answer;
  const show = (value) => about(value, unit);
  const special = answer.limitations.filter((l) => !['NO_OUTSIDE_EVALUATOR', 'FUTURE_LIKE_THE_PAST'].includes(l.code) && (l.code !== 'NO_GAIN_BEYOND_SIX_MONTHS' || answer.horizon >= 6));
  return (
    <div className="grid gap-x-10 gap-y-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <h2 className="font-sans text-ui font-medium tracking-normal text-fg-secondary">{C('nextMonth', { month: month(next.month) })}, {place}</h2>
          <StatusChip tone="info">{C('modelEstimate')}</StatusChip>
        </div>
        <MetricValue data-estimate-value size="hero" value={`≈ ${show(next.value)}`} unit={shownUnit(unit)}
          note={<><span className="font-semibold text-fg-primary" data-estimate-range>{C('range', { low: show(next.low), high: `${show(next.high)} ${shownUnit(unit)}` })}</span><span className="block">{C('rangeNote')}</span></>} />
        <p className="max-w-prose text-ui text-fg-secondary">{C('notReport')}</p>
        <div className="flex flex-wrap items-center gap-3 pt-1">
          <Button onClick={onMethod}>{C('method')}</Button>
          {answer.saved_id ? <StatusChip tone="success">{C('saved')}</StatusChip>
            : onSave && <Button variant="ghost" loading={save.busy} onClick={onSave}>{C('save')}</Button>}
        </div>
        {onSave && !answer.saved_id && <p className="max-w-prose text-caption text-fg-muted">{C('saveNote')}</p>}
        <Notice error={save.error} message={save.message} />
      </div>
      <dl className="content-start space-y-4 border-border-subtle lg:border-l lg:pl-8">
        <div><dt className="text-caption text-fg-muted">{C('sameMonth')}</dt><dd className="text-ui font-semibold tabular-nums text-fg-primary">{recorded(next.baseline, unit)} {shownUnit(unit)}</dd></div>
        <div data-history-quality><dt className="text-caption text-fg-muted">{C('history')}</dt>
          <dd className="text-ui text-fg-primary">{C('historyMonths', { have: data.usable_months, need: data.needed_months })}
            <span className="block text-fg-secondary">{data.missing.length ? C('missing', { count: data.missing.length, months: data.missing.map((m) => month(m.month)).join(', ') }) : C('complete')}</span></dd></div>
        <div data-limits><dt className="text-caption text-fg-muted">{C('drawer.limits')}</dt>
          <dd><ul className="mt-1 space-y-2 text-ui text-fg-secondary">{special.map((l) => <li key={l.code + (l.facility_id || '') + (l.activity_type || '')} className="border-l-2 border-status-warning pl-3">{limitText(l, { C, month, activity, names })}</li>)}</ul></dd></div>
      </dl>
    </div>
  );
}

const LEDGER = ['NO_RECORDS', 'TOO_FEW_MONTHS', 'TOO_FEW_MONTHS_IN_PART', 'NOT_MONTHLY', 'ZERO_HISTORY'];

function Declined({ answer, names, onShow }) {
  const { C, month, activity } = useClimateTexts();
  const { reasons, suggested_facility_id: other } = answer;
  const text = (r) => C(`reason.${r.code}`, {
    ...r, facility: names[r.facility_id] || r.facility_id, activity: r.activity_type && activity(r.activity_type),
    months: Array.isArray(r.months) ? r.months.map((m) => `${month(m.month)} (${C(`status.${m.status}`)})`).join(', ') : '',
  });
  const section = reasons.some((r) => r.code.startsWith('CALCULATION') || r.code === 'NO_CALCULATION') ? 'periods' : reasons.some((r) => LEDGER.includes(r.code)) ? 'ledger' : null;
  return (
    <EmptyState title={C('declined.title')} action={(
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        {other && <Button onClick={() => onShow(other)}>{C('declined.show', { facility: names[other] || other })}</Button>}
        {section && <Link href={sectionHref(section)} className="text-ui font-semibold text-accent underline underline-offset-4">{C(section === 'ledger' ? 'declined.openLedger' : 'declined.openPeriods')}</Link>}
      </div>)}>
      <p>{C('declined.body')}</p>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-fg-primary" data-reasons>{reasons.map((r) => <li key={r.code + (r.facility_id || '') + (r.activity_type || '')} data-reason={r.code}>{text(r)}</li>)}</ul>
    </EmptyState>
  );
}

function HistoryChart({ answer, title, scope }) {
  const { C, month } = useClimateTexts();
  const { unit, data } = answer;
  const rows = forecastRows(answer).map((r) => ({ ...r, missing: !['usable', 'estimate'].includes(r.status) }));
  if (!rows.some((r) => Number.isFinite(r.value))) return null;
  const words = Object.fromEntries(['recorded', 'estimate', 'range', 'baseline', 'missing', 'today'].map((k) => [k, C(`chart.${k}`)]));
  const u = shownUnit(unit);
  const say = (r) => `${month(r.month)}: ${r.status === 'estimate' ? `${C('chart.estimate')} ≈ ${about(r.estimate, unit)} ${u} (${about(r.low, unit)} – ${about(r.high, unit)}), ${C('chart.baseline')} ${recorded(r.baseline, unit)}`
    : r.missing ? C(`status.${r.status}`) : `${recorded(r.value, unit)} ${u}`}`;
  const ahead = answer.points.length;
  return (
    <TimeChart title={title} unit={u} rows={rows} scope={scope} words={{ ...words, axis: (from) => C('chart.axis', { from }) }}
      period={`${month(rows[0].month)} – ${month(rows.at(-1).month)}`} monthText={month} format={(v) => about(v, unit)} describe={say}
      summary={C(ahead ? 'chart.summary' : 'chart.summaryPast', { recorded: rows.filter((r) => Number.isFinite(r.value)).length, ahead })}
      source={[data.origin === 'FICTIONAL_DEMONSTRATION' && C('chart.fictional'), ahead ? C('chart.source', { month: month(data.last_month), model: answer.model.version }) : C('chart.declinedSource')].filter(Boolean).join(' ')}>
      <details className="text-ui">
        <summary className="w-fit cursor-pointer py-2 font-medium text-accent">{C('chart.table')}</summary>
        <Table caption={title} narrow tall rowKey="month" rows={[...rows].reverse()} columns={[
          { key: 'month', label: C('chart.month'), render: (r) => <span className="whitespace-nowrap">{month(r.month)}</span> },
          { key: 'kind', label: C('chart.kind'), render: (r) => (r.status === 'estimate' ? C('chart.estimate') : C(`status.${r.status}`)) },
          { key: 'value', label: `${C('chart.value')} (${u})`, align: 'right', render: (r) => <span className="tabular-nums">{r.status === 'estimate' ? `≈ ${about(r.estimate, unit)}` : recorded(r.value, unit) ?? '—'}</span> },
          { key: 'low', label: C('chart.low'), align: 'right', render: (r) => <span className="tabular-nums">{about(r.low, unit) ?? ''}</span> },
          { key: 'high', label: C('chart.high'), align: 'right', render: (r) => <span className="tabular-nums">{about(r.high, unit) ?? ''}</span> },
        ]} />
      </details>
    </TimeChart>
  );
}
