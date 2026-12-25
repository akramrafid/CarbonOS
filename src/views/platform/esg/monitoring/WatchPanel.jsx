'use client';

// Checks by a timer for one facility. The service runs them in a process of its own; this panel says whether it does, and what became of
// each check. It opens incidents about simulated meters only, and its notices go to a test file.
import { useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Loading, Notice, Panel, Select, Table, personName, useAction, useEsgData } from '../ui';
import { Chip, useAgain } from './parts';
import { METERS, useMonitoringTexts } from './texts';

const EVERY = [5, 15, 30, 60, 240, 1440];
const QUIET = [0, 60, 240, 1440, 10080];

export default function WatchPanel({ facility, names, zone, now, can, onOpen }) {
  const { M, t, when, code } = useMonitoringTexts();
  const path = `${METERS}/watch/${facility.id}`;
  const watch = useEsgData(path);
  useAgain(watch, now);
  const [changing, setChanging] = useState(false);
  const w = watch.data;
  const time = (minutes) => (minutes === 0 ? M('watch.noQuiet') : minutes < 120 ? M('minutes', { count: minutes }) : minutes < 2880 ? M('watch.hours', { count: minutes / 60 }) : M('watch.days', { count: minutes / 1440 }));
  return (
    <Panel title={M('watch.title')} description={M('watch.note')} data-watch={w?.state}
      actions={w?.can_enable && can.write && !changing && <Button onClick={() => setChanging(true)}>{M(w.enabled ? 'watch.change' : 'watch.start')}</Button>}>
      <Loading state={watch}>{w && (
        <>
          <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-ui text-fg-secondary" role="status">
            <Chip group="watch" value={w.state} />
            <span className="max-w-prose">{M(`watch.say.${w.state}`, { every: time(w.every_minutes), at: w.due_at && when(w.due_at, zone), count: w.failures, error: code('watchError', w.last_error) })}</span>
          </p>
          {!w.can_enable && <p className="text-ui text-fg-secondary">{M('watch.notReleased')}</p>}
          {changing && <WatchForm {...{ w, path, time }} onClose={() => setChanging(false)} onDone={() => { setChanging(false); watch.reload(); }} />}
          {w.enabled && <p className="text-caption text-fg-secondary">{M('watch.set', { who: personName(w.changed_by, t), at: when(w.changed_at, zone), from: M(`watch.from.${w.notify_from}`), quiet: time(w.quiet_minutes) })}</p>}
          {w.runs.length > 0 && (
            <details data-watch-runs><summary className="w-fit cursor-pointer py-2 text-ui font-medium text-accent">{M('watch.runs', { count: w.runs.length })}</summary>
              <Table caption={M('table', { what: M('watch.runsTitle') })} rows={w.runs} rowProps={(r) => ({ 'data-run': r.result })} columns={[
                { key: 'started_at', label: M('watch.began'), render: (r) => <span className="whitespace-nowrap tabular-nums">{when(r.started_at, zone)}</span> },
                { key: 'result', label: M('watch.result'), render: (r) => <><Chip group="run" value={r.result} />{r.error && <span className="block text-caption text-fg-secondary">{code('watchError', r.error)}</span>}</> },
                { key: 'found', label: M('watch.found'), align: 'right', render: (r) => (r.result === 'DONE' ? r.found : '—') },
                { key: 'continued', label: M('watch.continued'), align: 'right', render: (r) => (r.result === 'DONE' ? r.continued : '—') },
              ]} />
            </details>)}
          {w.notices.length > 0 && (
            <details data-notices><summary className="w-fit cursor-pointer py-2 text-ui font-medium text-accent">{M('watch.notices', { count: Object.values(w.notice_counts).reduce((a, b) => a + b, 0) })}</summary>
              <p className="max-w-prose pb-3 text-ui text-fg-secondary">{M('watch.noticesNote')}</p>
              <Table caption={M('table', { what: M('watch.noticesTitle') })} rows={w.notices} rowProps={(n) => ({ 'data-notice': n.state })} columns={[
                { key: 'created_at', label: M('watch.written'), render: (n) => <span className="whitespace-nowrap tabular-nums">{when(n.created_at, zone)}</span> },
                { key: 'rule', label: M('incidents.what'), render: (n) => <><Button variant="link" className="text-left" onClick={() => onOpen(n.incident_id)}>{code('rule', n.rule)}</Button><span className="block text-caption text-fg-secondary">{names[n.subject_id]}, {M(`watch.kind.${n.kind}`)}</span></> },
                { key: 'state', label: M('incidents.state'), render: (n) => <Chip group="sent" value={n.state} /> },
              ]} />
            </details>)}
        </>)}</Loading>
    </Panel>
  );
}

function WatchForm({ w, path, time, onClose, onDone }) {
  const { M } = useMonitoringTexts();
  const action = useAction();
  const [draft, setDraft] = useState({ every_minutes: w.every_minutes, quiet_minutes: w.quiet_minutes, notify_from: w.notify_from });
  const put = (key, number) => (e) => setDraft((d) => ({ ...d, [key]: number ? Number(e.target.value) : e.target.value }));
  const save = async (enabled) => { if (await action.run(() => esgSend('PUT', path, { ...draft, enabled }))) onDone(); };
  const choices = (list, now) => [...new Set([...list, now])].sort((a, b) => a - b).map((m) => [m, time(m)]);
  return (
    <form onSubmit={(e) => { e.preventDefault(); save(true); }} className="space-y-4 border-l-2 border-accent pl-4" data-form="watch">
      <div className="grid gap-4 sm:grid-cols-3">
        <Select label={M('watch.every')} value={draft.every_minutes} onChange={put('every_minutes', true)} options={choices(EVERY, w.every_minutes)} />
        <Select label={M('watch.notify')} value={draft.notify_from} onChange={put('notify_from')} options={['high', 'medium', 'low', 'none'].map((s) => [s, M(`watch.from.${s}`)])} />
        <Select label={M('watch.quiet')} hint={M('watch.quietHint')} value={draft.quiet_minutes} onChange={put('quiet_minutes', true)} options={choices(QUIET, w.quiet_minutes)} />
      </div>
      <Notice error={action.error} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" variant="primary" loading={action.busy}>{M(w.enabled ? 'watch.save' : 'watch.on')}</Button>
        {w.enabled && <Button disabled={action.busy} onClick={() => save(false)}>{M('watch.off')}</Button>}
        <Button variant="ghost" onClick={onClose}>{M('form.cancel')}</Button>
      </div>
    </form>
  );
}
