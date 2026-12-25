'use client';

// Small parts of the carbon pages: states without a green tick, forms, the choice of evidence, and one record with its decision.
import { useState } from 'react';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Field, Loading, Notice, formValues, useAction, useEsgData } from '../ui';
import { TONE, fitOf } from './carbonModel';
import { CARBON, useCarbonTexts } from './texts';

export const grid = 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3';

export function Chip({ group, value, ...rest }) {
  const { code } = useCarbonTexts();
  return <StatusChip tone={TONE[group]?.[value]} data-state={value} className="!whitespace-normal" {...rest}>{code(group, value)}</StatusChip>;
}
export function Fit({ evidence }) {
  const { code } = useCarbonTexts();
  const value = fitOf(evidence);
  return <StatusChip tone={value === 'COUNTS' ? 'info' : ['SIMULATED', 'EXAMPLE_DATA'].includes(value) ? 'neutral' : 'waiting'} data-fit={value} className="!whitespace-normal">{code('fit', value)}</StatusChip>;
}
/** Beside everything invented. A dashed frame, so it is also seen in print. */
export function Tag({ children, ...rest }) {
  return <span className="inline-flex w-fit shrink-0 items-center rounded border border-dashed border-status-warning px-1.5 py-px text-caption font-semibold text-fg-primary" {...rest}>{children}</span>;
}
/** The answer after saving. In the colour of information: green on a page about credits reads as "approved". */
export const Said = ({ children }) => (children ? <p role="status" className="border-l-2 border-status-info bg-status-info/10 px-3 py-2 text-ui text-fg-primary">{children}</p> : null);
export const Quiet = ({ children, ...rest }) => <p className="max-w-prose text-ui text-fg-secondary" {...rest}>{children}</p>;

export const Area = ({ label, hint, name, rows = 2, ...rest }) => (
  <Field label={label} hint={hint}>{(props) => <textarea {...props} name={name} rows={rows} maxLength={2000} className="w-full rounded-control border border-border-strong bg-bg-surface px-3 py-2 text-ui text-fg-primary disabled:opacity-60" {...rest} />}</Field>);

/** One form. `send` gets the filled-in fields and the form; `onDone` gets the answer of the service. */
export function Form({ name, submit, send, onDone, onCancel, disabled = false, children, primary = true }) {
  const { C } = useCarbonTexts();
  const action = useAction();
  const go = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const done = await action.run(() => send(formValues(form), form));
    if (done) onDone?.(done, form);
  };
  return (
    <form onSubmit={go} data-form={name} className="space-y-4">
      <fieldset disabled={disabled} className="min-w-0 space-y-4">{children}</fieldset>
      <Notice error={action.error} />
      {!disabled && <div className="flex flex-wrap gap-3"><Button type="submit" variant={primary ? 'primary' : 'secondary'} loading={action.busy}>{submit}</Button>{onCancel && <Button variant="ghost" onClick={onCancel}>{C('form.cancel')}</Button>}</div>}
    </form>);
}

/** A form that stays closed until somebody wants it. */
export function Folded({ label, name, children }) {
  const { C } = useCarbonTexts();
  const [open, setOpen] = useState(false);
  if (!open) return <Button onClick={() => setOpen(true)} data-open-form={name}>{label}</Button>;
  return (
    <section aria-label={label} className="space-y-4 border-l-2 border-accent pl-4">
      <div className="flex flex-wrap items-center justify-between gap-3"><h3 className="text-base font-semibold text-fg-primary">{label}</h3><Button size="sm" variant="ghost" onClick={() => setOpen(false)}>{C('close')}</Button></div>
      {children(() => setOpen(false))}
    </section>);
}

/** Tick boxes for the evidence of the project. Its place in the form is `name`; read it with `ticked(form, name)`. */
export function EvidencePick({ name, evidence, chosen = [] }) {
  const { C } = useCarbonTexts();
  const [count, setCount] = useState(chosen.length);
  if (!evidence.length) return <p className="text-caption text-fg-muted">{C('form.noEvidence')}</p>;
  return (
    <details className="text-ui">
      <summary className="cursor-pointer py-2 font-medium text-fg-primary">{C('form.evidenceChosen', { count })}</summary>
      <div role="group" aria-label={C('form.evidence')} className="space-y-1 pl-1">
        {evidence.map((e) => (
          <label key={e.record_key} className="flex items-start gap-3 py-1.5 text-fg-primary">
            <input type="checkbox" name={name} value={e.record_key} defaultChecked={chosen.includes(e.record_key)} onChange={(x) => setCount((n) => n + (x.target.checked ? 1 : -1))} className="mt-0.5 h-5 w-5 shrink-0 accent-accent" />
            <span className="min-w-0"><span className="block break-words">{e.title}</span><Fit evidence={e} /></span>
          </label>))}
      </div>
    </details>);
}
export const ticked = (form, name) => new FormData(form).getAll(name);

export function Decide({ path, own, onDone, name = 'decision' }) {
  const { C } = useCarbonTexts();
  const action = useAction();
  if (own) return <Quiet data-own>{C('record.own')}</Quiet>;
  const send = async (e) => {
    e.preventDefault();
    const { comment } = formValues(e.currentTarget);
    if (await action.run(() => esgSend('POST', path, { decision: e.nativeEvent.submitter.value, comment }))) onDone();
  };
  return (
    <form onSubmit={send} className="max-w-prose space-y-3 border-l-2 border-accent pl-4" data-form={name}>
      <Area name="comment" label={C('record.comment')} required minLength={3} />
      <Quiet>{C('record.internal')}</Quiet>
      <Notice error={action.error} />
      <div className="flex flex-wrap gap-3"><Button type="submit" value="ACCEPTED" disabled={action.busy}>{C('record.accept')}</Button><Button type="submit" value="RETURNED" variant="ghost" disabled={action.busy}>{C('record.giveBack')}</Button></div>
    </form>);
}

/** Under each record: its state, who wrote it, the decision of a second person, and its older versions. */
export function RecordLine({ record, can, me, reload, title }) {
  const { C, signed } = useCarbonTexts();
  const [open, setOpen] = useState(false);
  if (!record) return null;
  const last = record.decisions.at(-1);
  return (
    <div className="space-y-3" data-record={record.kind} data-record-state={record.state}>
      <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-caption text-fg-secondary">
        <Chip group="state" value={record.state} /><span>{C('version', { version: record.version })}</span><span>{signed(record)}</span>
        <Button variant="link" onClick={() => setOpen(true)}>{C('record.details')}<span className="sr-only">: {title || record.title}</span></Button>
      </p>
      {last && <p className="max-w-prose break-words text-ui text-fg-secondary">{C(`history.code.${last.code}`)}: {last.content.comment} ({signed(last)})</p>}
      {record.state === 'WAITING' && can.review && <Decide path={`${CARBON}/records/${record.id}/decision`} own={record.created_by === me} onDone={reload} />}
      {open && <RecordDrawer id={record.id} title={title || record.title} can={can} onClose={() => setOpen(false)} />}
    </div>);
}

function RecordDrawer({ id, title, can, onClose }) {
  const { C, signed } = useCarbonTexts();
  const state = useEsgData(`${CARBON}/records/${id}`);
  const r = state.data;
  return (
    <EvidenceDrawer title={C('record.of', { title })} onClose={onClose}>
      <Loading state={state}>{r && (
        <div className="space-y-5" data-record-drawer>
          <EvidenceSection title={C('record.fingerprint')}>
            <Quiet>{C(r.content_intact ? 'record.intact' : 'record.damaged')}</Quiet>
            <p className="break-all font-mono text-caption text-fg-secondary">{r.content_sha256}</p>
            {r.kind === 'EVIDENCE' && <Quiet>{C(r.source_changed ? 'evidence.changed' : 'evidence.unchanged')}</Quiet>}
          </EvidenceSection>
          <EvidenceSection title={C('record.versions')}>
            <ul className="space-y-1.5 text-ui text-fg-primary">{[...r.versions].reverse().map((v) => <li key={v.id}>{C('version', { version: v.version })} <span className="text-fg-secondary">{signed(v)}</span></li>)}</ul>
          </EvidenceSection>
          {r.decisions.length > 0 && <EvidenceSection title={C('record.decisions')}><Events rows={r.decisions} /></EvidenceSection>}
          <EvidenceSection title={C('record.comments')}>
            {r.comments.length ? <Events rows={r.comments} /> : <Quiet>{C('record.noComments')}</Quiet>}
            {(can.write || can.review) && r.project_id && <CommentForm projectId={r.project_id} recordId={r.id} onDone={state.reload} />}
          </EvidenceSection>
        </div>)}</Loading>
    </EvidenceDrawer>);
}
function Events({ rows }) {
  const { C, signed } = useCarbonTexts();
  return <ul className="space-y-3">{rows.map((e) => <li key={e.id} className="text-ui text-fg-primary"><p className="break-words">{e.content.comment || e.content.text}</p><p className="text-caption text-fg-secondary">{C(`history.code.${e.code}`)}, {signed(e)}</p></li>)}</ul>;
}
export function CommentForm({ projectId, recordId = null, onDone }) {
  const { C } = useCarbonTexts();
  return (
    <Form name="comment" submit={C('record.send')} primary={false} onDone={(_, form) => { form.reset(); onDone(); }} send={(v) => esgSend('POST', `${CARBON}/projects/${projectId}/comments`, { text: v.text, record_id: recordId })}>
      <Area name="text" label={C('record.addComment')} required minLength={3} />
    </Form>);
}

/** Why the fields below cannot be changed. */
export function Lock({ why }) {
  const { C } = useCarbonTexts();
  return why ? <p className="border-l-2 border-border-strong pl-3 text-ui text-fg-secondary" data-locked={why}>{C(`form.${why}`)}</p> : null;
}

/** Possible double counting, with the projects it is about. */
export function Findings({ items, names, here, onOpen }) {
  const { C, code } = useCarbonTexts();
  return (
    <ul className="space-y-4" data-findings>
      {items.map((f, i) => {
        const others = (f.projects || []).filter((p) => p !== here && names?.[p]);
        const more = f.detail.days ? C('checks.gapDays', { count: f.detail.days }) : f.detail.ha != null ? C('checks.overlapHa', { ha: f.detail.ha }) : null;
        return (
          <li key={i} data-finding={f.code} className="border-l-2 border-border-strong pl-3">
            <p className="text-ui font-medium text-fg-primary">{code('finding', f.code)}{more && ` ${more}`}</p>
            <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1"><Chip group="level" value={f.level} />
              {others.map((p) => <Button key={p} variant="link" onClick={() => onOpen(p)}>{names[p]}</Button>)}</div>
          </li>);
      })}
    </ul>);
}
export { EvidenceDrawer, EvidenceSection, Fact, FactList };
