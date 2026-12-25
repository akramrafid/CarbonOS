'use client';

// How long readings are kept. A policy needs two people; an archive is a copy with checksums. Nothing on this page deletes a reading.
import { useState } from 'react';
import { esgGet, esgSend } from '../../../../lib/esgApi';
import { formatQuantity } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Table, formValues, personName, useAction, useEsgData } from '../ui';
import { Decision } from './Decision';
import { Area } from './RegisterForms';
import { Chip } from './parts';
import { METERS, useMonitoringTexts } from './texts';

const PATH = `${METERS}/retention`;

export default function RetentionPanel({ zone, can, me }) {
  const { M } = useMonitoringTexts();
  const [open, setOpen] = useState(false); // the service counts every reading for this, so only when somebody asks
  return (
    <Panel title={M('keep.title')} description={M('keep.note')} data-retention actions={!open && <Button onClick={() => setOpen(true)}>{M('keep.open')}</Button>}>
      {open && <Content {...{ zone, can, me }} />}
    </Panel>
  );
}

function Content({ zone, can, me }) {
  const { M, t, when } = useMonitoringTexts();
  const found = useEsgData(PATH);
  const action = useAction();
  const [form, setForm] = useState(false);
  const [checked, setChecked] = useState({});
  const d = found.data;
  const day = (iso) => (iso ? when(iso, 'UTC', 'full') : '—');
  const name = (id) => d.facilities.find((f) => f.facility_id === id)?.facility || '—';
  const changed = () => { setForm(false); found.reload(); };
  const archive = async (facility_id) => { if (await action.run(() => esgSend('POST', `${PATH}/archives`, { facility_id }), M('keep.archived'))) changed(); };
  const check = async (id) => { const r = await action.run(() => esgGet(`${PATH}/archives/${id}`)); if (r) setChecked((c) => ({ ...c, [id]: r.file === 'WHOLE' && r.content && r.same_as_database ? 'SAME' : r.file === 'WHOLE' ? 'DIFFERS' : r.file })); };
  const rule = (p) => (p.archive_after_days === null ? M('keep.forever') : `${M('keep.archiveAfter', { count: p.archive_after_days })} ${p.keep_days === null ? M('keep.keptOn') : M('keep.keepFor', { count: p.keep_days })}${p.hold ? ` ${M('keep.onHold')}` : ''}`);
  return (
    <Loading tall state={found}>{d && (
      <div className="space-y-6">
        <p className="max-w-prose text-ui text-fg-primary" data-policy={d.policy?.version || 'none'}>{d.policy ? rule(d.policy) : M('keep.noPolicy')}</p>
        <Notice error={action.error} message={action.message} />
        {d.facilities.length > 0 && (
          <Table caption={M('table', { what: M('keep.stored') })} rowKey="facility_id" rows={d.facilities} columns={[
            { key: 'facility', label: M('facility') },
            { key: 'readings', label: M('keep.stored'), align: 'right', render: (f) => <span className="tabular-nums">{formatQuantity(f.readings)}</span> },
            { key: 'first_at', label: M('keep.since'), render: (f) => (f.first_at ? when(f.first_at, zone, 'full') : '—') },
            { key: 'archived_until', label: M('keep.archivedUntil'), render: (f) => day(f.archived_until) },
            { key: 'to_archive', label: M('keep.toArchive'), align: 'right', render: (f) => <span className="tabular-nums">{formatQuantity(f.to_archive)}{can.admin && f.to_archive > 0 && <Button size="sm" className="ml-3" disabled={action.busy} aria-label={`${M('keep.archive')}: ${f.facility}`} onClick={() => archive(f.facility_id)}>{M('keep.archive')}</Button>}</span> },
            { key: 'past_time', label: M('keep.pastTime'), align: 'right', render: (f) => <span className="tabular-nums">{formatQuantity(f.past_time)}{f.still_needed > 0 && <span className="block text-caption text-fg-secondary">{M('keep.needed', { count: f.still_needed })}</span>}</span> },
          ]} />)}
        <p className="max-w-prose text-ui text-fg-secondary" data-never-deletes>{M('keep.never')}</p>
        {d.archives.length > 0 && (
          <Table caption={M('table', { what: M('keep.archives') })} rows={d.archives} rowProps={(a) => ({ 'data-archive': a.id })} columns={[
            { key: 'facility_id', label: M('keep.archives'), render: (a) => <>{name(a.facility_id)}<span className="block text-caption text-fg-secondary">{day(a.since)} – {day(a.until)}</span></> },
            { key: 'readings', label: M('keep.stored'), align: 'right', render: (a) => <span className="tabular-nums">{formatQuantity(a.readings)}</span> },
            { key: 'file_sha256', label: 'SHA-256', render: (a) => <span className="font-mono text-caption" title={a.file_sha256}>{a.file_sha256.slice(0, 16)}…</span> },
            { key: 'check', label: M('keep.check'), render: (a) => (checked[a.id] ? <Chip group="archive" value={checked[a.id]} /> : <Button size="sm" disabled={action.busy} aria-label={`${M('keep.check')}: ${name(a.facility_id)}, ${day(a.until)}`} onClick={() => check(a.id)}>{M('keep.check')}</Button>) },
          ]} />)}
        {d.policies.filter((p) => p.state === 'PROPOSED').map((p) => (
          <article key={p.id} data-proposal className="space-y-3 border-t border-border-subtle pt-4">
            <p className="flex flex-wrap items-baseline gap-x-4 gap-y-1 text-ui"><span className="font-semibold text-fg-primary">{M('setup.version', { version: p.version })}</span><Chip group="decision" value="WAITING" /><span className="text-fg-primary">{rule(p)}</span></p>
            <p className="text-ui text-fg-secondary">{p.reason} ({personName(p.created_by, t)})</p>
            {!d.can_approve && <p className="text-ui text-fg-secondary">{M('keep.notReleased')}</p>}
            {can.review && <Decision path={`${PATH}/policies/${p.id}/decision`} own={p.created_by === me} onDone={changed} />}
          </article>))}
        {can.admin && (form ? <PolicyForm onDone={changed} onCancel={() => setForm(false)} /> : <Button onClick={() => setForm(true)}>{M('keep.propose')}</Button>)}
      </div>)}</Loading>
  );
}

function PolicyForm({ onDone, onCancel }) {
  const { M } = useMonitoringTexts();
  const action = useAction();
  const send = async (e) => {
    e.preventDefault();
    const v = formValues(e.currentTarget);
    const days = (x) => (x ? Number(x) : null);
    if (await action.run(() => esgSend('POST', `${PATH}/policies`, { archive_after_days: days(v.archive), keep_days: days(v.keep), hold: v.hold === 'on', reason: v.reason }))) onDone();
  };
  return (
    <form onSubmit={send} className="space-y-4 border-l-2 border-accent pl-4" data-form="retention">
      <div className="grid gap-4 sm:grid-cols-2">
        <Input name="archive" type="number" min={7} max={36500} label={M('keep.archiveDays')} hint={M('keep.archiveDaysHint')} />
        <Input name="keep" type="number" min={1825} max={36500} label={M('keep.keepDays')} hint={M('keep.keepDaysHint')} />
      </div>
      <label className="flex min-h-[44px] items-center gap-3 text-ui text-fg-primary sm:min-h-0"><input type="checkbox" name="hold" />{M('keep.hold')}</label>
      <Area name="reason" label={M('setup.reason')} />
      <Notice error={action.error} />
      <div className="flex flex-wrap gap-3"><Button type="submit" variant="primary" loading={action.busy}>{M('form.propose')}</Button><Button onClick={onCancel}>{M('form.cancel')}</Button></div>
    </form>
  );
}
