'use client';

// What a person should look at. An incident says what was seen; what it was is said by the person who closes it.
// The rules run when somebody asks for it and, where somebody switched that on, by a timer. No message leaves the platform.
import { useState } from 'react';
import { ChartFrame } from '../../../../components/ui/charts/ChartFrame';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Loading, Notice, Panel, Select, Table, useAction, useEsgData } from '../ui';
import IncidentDrawer from './IncidentDrawer';
import { TONE, byImportance, dayMarks, incidentRows } from './monitoringModel';
import { Chip, Simulated, useAgain } from './parts';
import WatchPanel from './WatchPanel';
import { METERS, useMonitoringTexts } from './texts';

const LIMIT = 100;

export default function IncidentsView({ facility, points, devices, zone, can, now, reload, choosePoint, chooseRange, subject }) {
  const { M, when, code } = useMonitoringTexts();
  const [filters, setFilters] = useState({ only: 'open', subject });
  const [open, setOpen] = useState(null);
  const action = useAction();
  const list = useEsgData(`${METERS}/incidents?${new URLSearchParams({ facility_id: facility.id, limit: LIMIT, only_open: filters.only === 'open', ...(filters.subject ? { subject_id: filters.subject } : {}) })}`);
  useAgain(list, now);
  const names = Object.fromEntries([...points, ...devices].map((x) => [x.id, x.name]));
  const items = byImportance(list.data?.items || []);
  const outcomes = Object.entries(list.data?.outcomes || {});
  const changed = () => { list.reload(); reload(); };
  const check = async () => { if (await action.run(() => esgSend('POST', `${METERS}/incidents/check`), (r) => M('incidents.done', { found: r.new, continued: r.continued }))) changed(); };
  const label = (i) => M('incidents.openOne', { rule: code('rule', i.rule), name: names[i.subject_id] || '' });
  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-3">
        <p className="max-w-prose text-ui text-fg-secondary">{M('incidents.intro')}</p>
        {can.write && <Button variant="primary" loading={action.busy} onClick={check} data-check>{M('incidents.check')}</Button>}
      </div>
      <Notice error={action.error} message={action.message} />
      <div className="grid gap-4 sm:grid-cols-2 lg:max-w-2xl">
        <Select label={M('incidents.show')} value={filters.only} onChange={(e) => setFilters((f) => ({ ...f, only: e.target.value }))} options={[['open', M('incidents.onlyOpen')], ['all', M('incidents.all')]]} />
        <Select label={M('incidents.subject')} value={filters.subject} onChange={(e) => setFilters((f) => ({ ...f, subject: e.target.value }))} options={[['', M('incidents.every')], ...[...points, ...devices.filter((d) => d.role === 'GATEWAY')].map((p) => [p.id, p.name])]} />
      </div>
      <Loading tall state={list} empty={M(can.write ? 'incidents.noneYet' : 'incidents.none')}>
        <Panel title={M('incidents.list')}>
          <Table caption={M('table', { what: M('incidents.list') })} rows={items} rowProps={(i) => ({ 'data-incident': i.rule })} columns={[
            { key: 'severity', label: M('incidents.severity'), render: (i) => <StatusChip tone={TONE.severity[i.severity]}>{M(`severity.${i.severity}`)}</StatusChip> },
            { key: 'rule', label: M('incidents.what'), render: (i) => <><Button variant="link" className="text-left" aria-label={label(i)} onClick={() => setOpen(i.id)}>{code('rule', i.rule)}</Button><span className="block text-caption text-fg-secondary">{names[i.subject_id]}</span>{i.simulated && <Simulated />}</> },
            { key: 'last_at', label: M('incidents.last'), render: (i) => <span className="tabular-nums">{when(i.last_at, zone)}{i.first_at !== i.last_at && <span className="block text-caption text-fg-secondary">{M('incidents.since', { at: when(i.first_at, zone) })}</span>}</span> },
            { key: 'state', label: M('incidents.state'), render: (i) => <><Chip group="incident" value={i.state} />{i.overdue && <span className="block text-caption font-semibold text-status-danger" data-overdue>{M('incidents.overdue')}</span>}</> },
          ]} />
          {list.data?.total > items.length && <p className="text-caption text-fg-muted">{M('incidents.showing', { shown: items.length, total: list.data.total })}</p>}
        </Panel>
        <Line {...{ items, names, zone, label }} onOpen={setOpen} />
      </Loading>
      <WatchPanel key={facility.id} {...{ facility, names, zone, now, can }} onOpen={setOpen} />
      {outcomes.length > 0 && (
        <Panel title={M('incidents.outcomes')} description={M('incidents.outcomesNote')}>
          <ul className="flex flex-wrap gap-x-8 gap-y-2 text-ui">{outcomes.map(([k, n]) => <li key={k}><span className="font-semibold tabular-nums text-fg-primary">{n}</span> <span className="text-fg-secondary">{M(`outcome.${k}`)}</span></li>)}</ul>
        </Panel>)}
      {open && <IncidentDrawer id={open} list={items.map((i) => i.id)} onMove={setOpen} {...{ points, zone, can, now, choosePoint, chooseRange }} onClose={() => setOpen(null)} onChanged={changed} />}
    </div>
  );
}

const BAR = { high: 'bg-status-danger', medium: 'bg-status-warning', low: 'bg-status-info' };

/** When each incident was first and last seen, a line for each meter. The table below has the same dates. */
function Line({ items, names, zone, label, onOpen }) {
  const { M, when } = useMonitoringTexts();
  const line = incidentRows(items, names);
  if (!line) return null;
  const days = dayMarks(Date.parse(line.from), Date.parse(line.to), zone);
  const every = Math.ceil(days.length / 7);
  return (
    <ChartFrame title={M('incidents.line')} period={`${when(line.from, zone)} – ${when(line.to, zone)}`} data-incident-line
      legend={<ul className="flex flex-wrap gap-x-5 gap-y-1 text-caption text-fg-secondary">{Object.keys(BAR).map((s) => <li key={s} className="inline-flex items-center gap-2"><span aria-hidden="true" className={`h-2.5 w-5 rounded-sm ${BAR[s]}`} />{M(`severity.${s}`)}</li>)}</ul>}>
      <div className="border-b border-border-subtle">
        {line.rows.map((row) => (
          <div key={row.id} className="grid items-center gap-x-4 border-t border-border-subtle py-1.5 sm:grid-cols-[13rem_minmax(0,1fr)]">
            <p className="truncate text-caption text-fg-primary">{row.name}</p>
            <div className="relative space-y-0.5 pr-6"><span aria-hidden="true" className="absolute inset-y-0 left-0 right-6">{days.map((d) => <span key={d.iso} className="absolute inset-y-0 border-l border-border-subtle" style={{ left: `${d.left}%` }} />)}</span>{row.items.map((i) => (
              <div key={i.id} className="relative h-7">
                <button type="button" aria-label={label(i)} title={label(i)} onClick={() => onOpen(i.id)} className="group absolute inset-y-0 flex min-w-6 items-center" style={{ left: `${i.left}%`, width: `${i.width}%` }}>
                  <span className={`h-3 w-full rounded-sm ring-fg-primary group-hover:ring-2 ${BAR[i.severity]} ${['RESOLVED', 'DISMISSED'].includes(i.state) ? 'opacity-40' : ''}`} />
                </button>
              </div>))}</div>
          </div>))}
      </div>
      <div aria-hidden="true" className="grid gap-x-4 text-caption tabular-nums text-fg-muted sm:grid-cols-[13rem_minmax(0,1fr)]"><span className="max-sm:hidden" />
        <div className="relative mr-6 h-5">{days.filter((d, n) => n % every === 0 && d.left < 90).map((d, n) => <span key={d.iso} className={`absolute whitespace-nowrap ${n % 2 ? 'max-sm:hidden' : ''}`} style={{ left: `${d.left}%` }}>{when(d.iso, zone, 'short')}</span>)}</div></div>
    </ChartFrame>
  );
}
