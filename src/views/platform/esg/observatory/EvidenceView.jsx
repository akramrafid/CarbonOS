'use client';

// From an image to a credit: which steps have evidence, the results that were kept, and the summaries made of them. The
// service decides about every step; no path here leads to an amount.
import { useState } from 'react';
import { esgSaveDownload, esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Table, personName, useAction, useEsgData } from '../ui';
import { RecordDrawer } from './RecordDrawer';
import { Overlaps } from './SiteForm';
import { StateChip } from './parts';
import { plotsFrom } from './observatoryModel';
import { GEO, useObservatoryTexts } from './texts';

export default function EvidenceView({ site, can, me }) {
  const { G, t, language } = useObservatoryTexts();
  const base = `${GEO}/sites/${site.site_id}`;
  const gate = useEsgData(`${base}/gate`);
  const results = useEsgData(`${base}/records?kind=RESULT`);
  const reports = useEsgData(`${base}/records?kind=REPORT`);
  const [opened, setOpened] = useState(null);
  const make = useAction();
  const get = useAction();
  const by = (r) => G('report.version', { n: r.version, who: personName(r.created_by, t), when: formatMoment(r.created_at, language) });
  const open = (r) => <Button size="sm" aria-label={`${G('field.open')}: ${r.title}`} onClick={() => setOpened(r.id)}>{G('field.open')}</Button>;
  const refresh = () => { gate.reload(); results.reload(); reports.reload(); };
  const makeReport = async () => { if (await make.run(() => esgSend('POST', `${base}/reports`), (r) => G('report.made', { n: r.version }))) refresh(); };
  return (
    <div className="space-y-8">
      <Panel title={G('gate.title')} description={G('gate.note')}><Loading state={gate}>{gate.data && <Ladder gate={gate.data} />}</Loading><Overlaps site={site} /></Panel>
      <Panel title={G('results.title')} description={G('results.note')}>
        <Loading state={results} empty={G('results.none')}>
          <Table caption={G('table', { name: G('results.title') })} rows={results.data?.items || []} rowProps={(r) => ({ 'data-result': r.analysis })} columns={[
            { key: 'title', label: G('results.name'), render: (r) => <><span className="font-medium">{r.title}</span><span className="block text-caption text-fg-muted">{G(`results.${r.analysis}`)}. {by(r)}</span></> },
            { key: 'state', label: G('scene.state'), render: (r) => <StateChip value={r.state} /> }, { key: 'do', label: G('field.open'), hideLabel: true, render: open }]} />
        </Loading>
      </Panel>
      <Panel title={G('report.title')} description={G('report.note')} actions={can.write && site.precise && <Button loading={make.busy} onClick={makeReport}>{G('report.make')}</Button>}>
        <Notice error={make.error || get.error} message={make.message} />
        <Loading state={reports} empty={G('report.none')}>
          <Table caption={G('table', { name: G('report.title') })} rows={reports.data?.items || []} rowProps={(r) => ({ 'data-report': r.version })} columns={[
            { key: 'title', label: G('results.name'), render: (r) => <><span className="font-medium">{r.title}</span><span className="block text-caption text-fg-muted">{by(r)}</span></> },
            { key: 'state', label: G('scene.state'), render: (r) => <StateChip value={r.state} /> },
            { key: 'do', label: G('field.open'), hideLabel: true, render: (r) => <div className="flex flex-wrap gap-2 max-sm:justify-end sm:justify-end">{open(r)}
              {['json', 'csv'].map((f) => <Button key={f} size="sm" variant="ghost" aria-label={`${G(`report.${f}`)}: ${r.title}`} onClick={() => get.run(() => esgSaveDownload(`${GEO}/records/${r.id}/export?format=${f}`, `monitoring-summary.${f}`))}>{G(`report.${f}`)}</Button>)}</div> }]} />
        </Loading>
      </Panel>
      {can.write && site.precise && <Controls base={base} onDone={refresh} />}
      {opened && <RecordDrawer id={opened} {...{ me, can }} onClose={() => setOpened(null)} onChanged={refresh} />}
    </div>);
}

function Ladder({ gate }) {
  const { G, code } = useObservatoryTexts();
  return (
    <div className="space-y-4" data-gate={gate.status}>
      <p className="flex flex-wrap items-baseline gap-x-4"><strong className="text-h3 font-bold text-fg-primary">{G(`gate.${gate.status}`)}</strong><span className="text-ui text-fg-secondary">{G('gate.met', { met: gate.met, all: gate.steps.length })}</span></p>
      {gate.ready_for_outside_review && <p className="text-ui text-fg-primary">{G('gate.ready')}</p>}
      <ol className="border-y border-border-subtle">
        {gate.steps.map((s, i) => (
          <li key={s.step} data-step={s.step} data-step-state={s.state} className="grid grid-cols-[1.75rem_minmax(0,1fr)] gap-x-3 border-b border-border-subtle py-2.5 last:border-0 sm:grid-cols-[1.75rem_minmax(0,1fr)_11rem]">
            <span aria-hidden="true" className="text-ui tabular-nums text-fg-muted">{i + 1}</span>
            <div className="min-w-0 text-ui"><p className="font-medium text-fg-primary">{G(`step.${s.step}`)}</p>{s.reasons.map((r) => <p key={r} className="text-fg-secondary">{code('reason', r)}</p>)}</div>
            <div className="max-sm:col-start-2"><StateChip value={s.state} group="gate" /></div>
          </li>))}
      </ol>
    </div>);
}

function Controls({ base, onDone }) {
  const { G } = useObservatoryTexts();
  const action = useAction();
  const [table, setTable] = useState(null);
  const read = async (e) => { const file = e.target.files?.[0]; setTable(file ? plotsFrom(await file.text()) : null); };
  const send = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    if (table?.error || !table) return;
    if (await action.run(() => esgSend('POST', `${base}/controls`, { ...table, start: Number(f.start), k: Number(f.k), origin_note: f.origin_note }), G('controls.done'))) onDone();
  };
  return (
    <Panel title={G('controls.title')} description={G('controls.note')}>
      <details className="text-ui"><summary className="cursor-pointer py-2 font-medium text-fg-primary">{G('controls.run')}</summary>
        <form onSubmit={send} className="grid max-w-3xl gap-4 pt-2 sm:grid-cols-2" data-controls-form>
          <div className="sm:col-span-2"><Input type="file" accept=".csv,text/csv" required label={G('controls.file')} hint={G('controls.columns')} error={table?.error && G('controls.bad', { why: table.error })} onChange={read} /></div>
          <Input type="number" name="start" required min={1980} max={2100} label={G('controls.start')} /><Input type="number" name="k" required min={1} max={10} defaultValue={1} label={G('controls.k')} />
          <div className="sm:col-span-2"><Input name="origin_note" required minLength={3} maxLength={500} label={G('controls.origin')} /></div>
          <div className="space-y-3 sm:col-span-2"><Notice error={action.error} message={action.message} /><p className="text-caption text-fg-secondary">{G('controls.additional')}</p><Button type="submit" loading={action.busy}>{G('controls.run')}</Button></div>
        </form></details>
    </Panel>);
}
