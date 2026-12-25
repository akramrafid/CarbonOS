'use client';

// Months and records worth a check. A flag is a question about the approved records: it proves nothing and changes nothing.
// The rules run when a person asks for it; no schedule and no sensor stands behind this list.
import { useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { FilterBar } from '../../../../components/ui/FilterBar';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { ChartFrame } from '../../../../components/ui/charts/ChartFrame';
import { esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Loading, Notice, Panel, Select, Table, keepInAddress, personName, useAction, useEsgData } from '../ui';
import AlertDrawer from './AlertDrawer';
import { SEVERITY_TONE, STATE_TONE, about, recorded, shownUnit, timeline } from './climateModel';
import { useClimateTexts } from './texts';

const NO_FILTERS = { status: '', severity: '', category: '', facility_id: '' };
const LIMIT = 200;

export default function AlertsView({ can, facilities, names }) {
  const { t, C, language, month, activity } = useClimateTexts();
  const A = (key, options) => C(`alerts.${key}`, options);
  const asked = useSearchParams().get('facility');
  const [filters, setFilters] = useState({ ...NO_FILTERS, facility_id: facilities.find((f) => f.id === asked)?.id || '' });
  const [open, setOpen] = useState(null);
  const action = useAction();
  const alerts = useEsgData(`/api/esg/climate/alerts?${new URLSearchParams({ limit: LIMIT, ...Object.fromEntries(Object.entries(filters).filter(([, v]) => v)) })}`);
  const rows = alerts.data?.items || [];
  const last = alerts.data?.last_check;
  const filtered = Object.values(filters).some(Boolean);
  const check = async () => {
    if (await action.run(() => esgSend('POST', '/api/esg/climate/alerts/check'), (done) => A('done', { count: done.new }))) alerts.reload();
  };
  const filter = (key) => (e) => { setFilters((f) => ({ ...f, [key]: e.target.value })); if (key === 'facility_id') keepInAddress('facility', e.target.value); };
  const options = (group, ids) => [['', A('all')], ...ids.map((id) => [id, A(`${group}.${id}`)])];
  const label = (a) => A('open', { rule: A(`rule.${a.rule}`), activity: activity(a.activity_type), month: month(a.month) });
  const expected = (a) => (a.expected_low !== null && a.expected_high !== null
    ? `${about(a.expected_low, a.unit)} – ${about(a.expected_high, a.unit)}` : about(a.expected, a.unit) && `≈ ${about(a.expected, a.unit)}`);

  return (
    <section aria-label={C('alertsTab')} className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-3">
        <div className="max-w-prose space-y-1 text-ui text-fg-secondary">
          <p>{A('intro')}</p>
          {alerts.data && <p data-last-check>{last ? A('last', { at: formatMoment(last.at, language), by: personName(last.by, t) }) : A('never')}{last?.data_changed && <> <span className="font-semibold text-fg-primary">{A('changed')}</span></>}</p>}
        </div>
        {can.write && <Button variant="primary" loading={action.busy} onClick={check}>{A('check')}</Button>}
      </div>
      <Notice error={action.error} message={action.message} />
      <FilterBar label={A('filters')}>
        <Select label={A('status')} value={filters.status} onChange={filter('status')} options={options('st', Object.keys(STATE_TONE))} />
        <Select label={A('severity')} value={filters.severity} onChange={filter('severity')} options={options('sev', Object.keys(SEVERITY_TONE))} />
        <Select label={A('category')} value={filters.category} onChange={filter('category')} options={options('cat', ['data_quality', 'operational', 'statistical', 'reporting'])} />
        <Select label={C('facility')} value={filters.facility_id} onChange={filter('facility_id')} options={[['', A('all')], ...facilities.map((f) => [f.id, f.name])]} />
      </FilterBar>
      <Loading tall state={alerts} empty={A(filtered ? 'none' : last ? 'emptyAfter' : 'emptyBefore')}>
        <Timeline rows={rows} names={names} month={month} label={label} onOpen={setOpen} A={A} />
        <Panel title={A('list')}>
          <Table caption={C('tableOf', { title: A('list') })} rows={rows} rowProps={(a) => ({ 'data-alert': a.rule })} columns={[
            { key: 'severity', label: A('severity'), render: (a) => <StatusChip tone={SEVERITY_TONE[a.severity]} data-severity={a.severity}>{A(`sev.${a.severity}`)}</StatusChip> },
            { key: 'rule', label: A('what'), render: (a) => <>
              <Button variant="link" className="text-left" aria-label={label(a)} onClick={() => setOpen(a.id)}>{A(`rule.${a.rule}`)}</Button>
              <span className="block text-caption text-fg-secondary">{activity(a.activity_type)}, {names[a.facility_id] || a.facility_id}</span></> },
            { key: 'month', label: A('month'), render: (a) => <span className="whitespace-nowrap">{month(a.month)}</span> },
            { key: 'observed', label: A('observed'), align: 'right', render: (a) => <span className="whitespace-nowrap tabular-nums">{a.observed === null ? A('nothing') : `${recorded(a.observed, a.unit)} ${shownUnit(a.unit)}`}</span> },
            { key: 'expected', label: A('expected'), align: 'right', render: (a) => <span className="whitespace-nowrap tabular-nums text-fg-secondary">{expected(a) ? `${expected(a)} ${shownUnit(a.unit)}` : '—'}</span> },
            { key: 'status', label: A('status'), render: (a) => <><StatusChip tone={STATE_TONE[a.status]} data-alert-status={a.status}>{A(`st.${a.status}`)}</StatusChip>{!a.present && <span className="block text-caption text-fg-secondary">{A('gone')}</span>}</> },
          ]} />
          <p className="text-caption text-fg-muted">{A('showing', { shown: rows.length, total: alerts.data?.total ?? 0 })}{last && `. ${A('rulesVersion', { version: last.rules_version })}`}</p>
        </Panel>
      </Loading>
      {open && <AlertDrawer id={open} can={can} names={names} onClose={() => setOpen(null)} onChanged={alerts.reload} />}
    </section>
  );
}

const SHAPE = {
  high: ['text-status-danger', <path key="s" d="M6 1.2 11.2 10.6H.8z" fill="currentColor" />],
  medium: ['text-status-warning', <circle key="s" cx="6" cy="6" r="4.6" fill="currentColor" />],
  low: ['text-status-info', <rect key="s" x="2.4" y="2.4" width="7.2" height="7.2" fill="currentColor" transform="rotate(45 6 6)" />],
};

/** On a phone only part of the year fits: the newest months are shown first. */
const newestFirst = (el) => { if (el) el.scrollLeft = el.scrollWidth; };

/** Where the flags lie in time, a row for each facility. Every mark opens its flag. */
function Timeline({ rows, names, month, label, onOpen, A }) {
  const line = timeline(rows);
  return (
    <ChartFrame title={A('timeline')} period={line.months.length ? `${month(line.months[0])} – ${month(line.months.at(-1))}` : ''} source={A('timelineSource')} data-timeline
      legend={<ul className="flex flex-wrap gap-x-5 gap-y-1 text-caption text-fg-secondary">{Object.entries(SHAPE).map(([id, [color, mark]]) => (
        <li key={id} className="inline-flex items-center gap-1.5"><svg viewBox="0 0 12 12" aria-hidden="true" className={`h-3 w-3 ${color}`}>{mark}</svg>{A(`sev.${id}`)}</li>))}</ul>}>
      <div ref={newestFirst} className="relative overflow-x-auto pb-1">
        <div className="grid w-max min-w-full" style={{ gridTemplateColumns: `minmax(7rem, 12rem) repeat(${line.months.length}, minmax(1.75rem, 1fr))` }}>
          {line.rows.map((row) => [
            <p key={row.id} className="sticky left-0 z-[1] flex items-center border-t border-border-subtle bg-bg-canvas py-2 pr-3 text-caption text-fg-primary">{names[row.id] || row.id}</p>,
            ...row.cells.map((cell, i) => (
              <div key={`${row.id}${line.months[i]}`} className="flex flex-col items-center justify-center border-l border-t border-border-subtle py-1">
                {cell.map((a) => (
                  <button key={a.id} type="button" aria-label={label(a)} title={label(a)} onClick={() => onOpen(a.id)} className={`grid h-7 w-7 place-items-center rounded-control hover:bg-bg-elevated ${SHAPE[a.severity][0]} ${['RESOLVED', 'DISMISSED'].includes(a.status) || !a.present ? 'opacity-50' : ''}`}>
                    <svg viewBox="0 0 12 12" aria-hidden="true" className="h-3.5 w-3.5">{SHAPE[a.severity][1]}</svg>
                  </button>
                ))}
              </div>
            )),
          ])}
          <span aria-hidden="true" className="sticky left-0 z-[1] border-t border-border-subtle bg-bg-canvas" />
          {line.months.map((m, i) => (
            <span key={m} aria-hidden="true" className="relative h-6 border-l border-t border-border-subtle text-caption text-fg-muted">
              {['01', '07'].includes(m.slice(5, 7)) && i < line.months.length - 2 && <span className="absolute left-1 top-1 whitespace-nowrap">{month(m)}</span>}
            </span>
          ))}
        </div>
      </div>
    </ChartFrame>
  );
}
