'use client';

// Monitoring periods and reports. A report copies figures out of evidence; nobody types one, and none is an amount of reductions.
import { useMemo, useState } from 'react';
import { esgGet, esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Panel, Select, Table, formatQuantity, useAction } from '../ui';
import { Area, Fit, Folded, Form, Quiet, RecordLine, Said, grid } from './parts';
import { CARBON, useCarbonTexts } from './texts';

export default function MonitoringPart({ project: p, reload, can, me }) {
  const { C, day } = useCarbonTexts();
  const [said, setSaid] = useState(null);
  const over = ['WITHDRAWN', 'CLOSED'].includes(p.stage);
  const saved = (close) => () => { close(); setSaid(C('form.saved')); reload(); };
  return (
    <>
      <Panel title={C('period.title')} description={C('period.note')}>
        <Said>{said}</Said>
        {p.periods.length === 0 ? <Quiet>{C('period.empty')}</Quiet> : (
          <ul className="space-y-5">{p.periods.map((x) => (
            <li key={x.id} className="space-y-2" data-period={x.record_key}><p className="text-ui font-semibold text-fg-primary">{x.title} <span className="font-normal text-fg-secondary">{day(x.content.first, x.content.last)}</span></p>{x.content.plan && <Quiet>{x.content.plan}</Quiet>}<RecordLine record={x} {...{ can, me, reload }} /></li>))}</ul>)}
        {can.write && !over && <Folded label={C('period.add')} name="period">{(close) => <PeriodForm project={p} onCancel={close} onDone={saved(close)} />}</Folded>}
      </Panel>
      <Panel title={C('report.title')} description={C('report.note')}>
        {p.reports.length === 0 ? <Quiet>{C('report.empty')}</Quiet> : <ul className="space-y-8">{p.reports.map((x) => <li key={x.id}><Report report={x} {...{ can, me, reload }} /></li>)}</ul>}
        {can.write && !over && (p.periods.length ? <Folded label={C('report.add')} name="report">{(close) => <ReportForm project={p} onCancel={close} onDone={saved(close)} />}</Folded> : <Quiet>{C('report.needPeriod')}</Quiet>)}
      </Panel>
    </>);
}

function PeriodForm({ project: p, onDone, onCancel }) {
  const { C } = useCarbonTexts();
  const key = useMemo(() => crypto.randomUUID(), []);
  const [first, setFirst] = useState('');
  return (
    <Form name="period" submit={C('period.add')} onDone={onDone} onCancel={onCancel} send={(v) => esgSend('POST', `${CARBON}/projects/${p.id}/periods`, { name: v.name, first: v.first, last: v.last, plan: v.plan || null, client_key: key })}>
      <div className={grid}><Input name="name" required maxLength={200} label={C('period.name')} /><Input type="date" name="first" required min={p.project.content.start_date} label={C('period.first')} value={first} onChange={(e) => setFirst(e.target.value)} /><Input type="date" name="last" required min={first || undefined} label={C('period.last')} /></div>
      <Area name="plan" label={`${C('period.plan')} (${C('optional')})`} />
    </Form>);
}

function ReportForm({ project: p, onDone, onCancel }) {
  const { C, figure } = useCarbonTexts();
  const rows = p.evidence.flatMap((e) => e.content.figures.map((f) => ({ e, f, id: `${e.record_key}|${f.key}` })));
  return (
    <Form name="report" submit={C('report.add')} onDone={onDone} onCancel={onCancel} send={(v, form) => esgSend('POST', `${CARBON}/projects/${p.id}/reports`, { period_key: v.period_key, text: v.text, figures: new FormData(form).getAll('figure').map((x) => ({ evidence_key: x.slice(0, x.indexOf('|')), figure: x.slice(x.indexOf('|') + 1) })) })}>
      <Select name="period_key" label={C('report.period')} options={p.periods.map((x) => [x.record_key, x.title])} />
      <Area name="text" label={C('report.text')} required rows={3} />
      <fieldset className="space-y-1"><legend className="text-caption font-medium text-fg-secondary">{C('report.figures')}</legend>
        {rows.length === 0 && <Quiet>{C('report.noFigures')}</Quiet>}
        {rows.map(({ e, f, id }, i) => <label key={`${id}-${i}`} className="flex items-start gap-3 py-1.5 text-ui text-fg-primary"><input type="checkbox" name="figure" value={id} className="mt-0.5 h-5 w-5 shrink-0 accent-accent" /><span className="min-w-0"><span className="block break-words">{figure(f.key)}: {formatQuantity(f.value)} {f.unit} <span className="text-fg-secondary">({e.title})</span></span><Fit evidence={e} /></span></label>)}
      </fieldset>
    </Form>);
}

function Report({ report: r, can, me, reload }) {
  const { C, figure, day } = useCarbonTexts();
  const action = useAction();
  const [trace, setTrace] = useState(null);
  const c = r.content;
  const follow = async () => { const x = await action.run(() => esgGet(`${CARBON}/records/${r.id}/trace`)); if (x) setTrace(x); };
  const now = (i) => trace && trace.figures[i];
  return (
    <article className="space-y-3" data-report={r.record_key} aria-label={r.title}>
      <h3 className="text-base font-semibold text-fg-primary">{r.title} <span className="font-normal text-fg-secondary">{day(c.first, c.last)}</span></h3>
      <p className="max-w-prose whitespace-pre-line break-words text-ui text-fg-primary">{c.text}</p>
      {c.figures.length > 0 && (
        <Table caption={C('report.figures')} rows={c.figures.map((f, i) => ({ ...f, i }))} rowKey="i" columns={[
          { key: 'key', label: C('report.figure'), render: (f) => figure(f.key) },
          { key: 'value', label: C('report.value'), align: 'right', render: (f) => (f.hidden ? C('report.hidden') : `${formatQuantity(f.value)} ${f.unit}`) },
          { key: 'source', label: C('report.from'), render: (f) => <span>{C(`source.${f.source}`)}{now(f.i) && <span className="block text-caption text-fg-secondary" data-traced={now(f.i).source_unchanged}>{C(now(f.i).source_unchanged ? 'report.matches' : 'report.differs')}</span>}</span> },
          { key: 'counts', label: C('evidence.counts'), render: (f) => <Fit evidence={f} /> },
        ]} />)}
      {c.gaps.length > 0 && <div className="text-ui"><p className="font-medium text-fg-primary">{C('report.gaps')}</p><ul className="text-fg-secondary">{c.gaps.map((g) => <li key={g} data-gap={g}>{C(`fit.${g}`)}</li>)}</ul></div>}
      {!can.facilityOnly && (c.figures.length ? <Button size="sm" loading={action.busy} onClick={follow}>{C('report.trace')}</Button> : <p className="text-caption text-fg-muted">{C('report.noTrace')}</p>)}
      {trace && <Said>{C(trace.all_good ? 'report.good' : 'report.bad')}</Said>}
      <Notice error={action.error} />
      <RecordLine record={r} {...{ can, me, reload }} />
    </article>);
}
