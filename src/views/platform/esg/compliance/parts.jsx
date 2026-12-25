'use client';

// What the views of the Compliance Command Center share: the readiness word, versions with their review, and small forms.
import { useState } from 'react';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { esgSaveDownload, esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Field, Input, Loading, Notice, Panel, Select, Table, personName, useAction, useEsgData } from '../ui';
import { API, useComplianceTexts } from './texts';

// No class is a green tick: "supported" says that the information is there and somebody looked at it, and no more.
const CLASS_TONE = { SUPPORTED: 'info', PARTLY_SUPPORTED: 'waiting', MISSING_EVIDENCE: 'danger', HUMAN_INTERPRETATION: 'waiting', NOT_APPLICABLE: 'neutral', SOURCE_NOT_VERIFIED: 'danger', CALCULATION_BLOCKED: 'danger', OUTSIDE_CAPABILITY: 'neutral' };
export const CLASSES = Object.keys(CLASS_TONE);
const NEED_TONE = { MET: 'info', PARTIAL: 'waiting', UNREVIEWED: 'waiting', MISSING: 'danger', BLOCKED: 'danger', EXPIRED: 'danger', UNDATED: 'waiting' };
const STATE_TONE = { REVIEWED: 'info', ACTIVE: 'info', APPROVED: 'info', RETURNED: 'danger', WITHDRAWN: 'danger', SUPERSEDED: 'neutral', METHODOLOGY_REVIEWED: 'waiting', NOT_REVIEWED: 'waiting', SOURCE_CHECKED: 'info', DRAFT: 'waiting',
  CALCULATED: 'info', NOT_CALCULABLE: 'danger', ACCEPTED: 'info', SUBMITTED: 'waiting', REQUESTED: 'waiting', MORE_EVIDENCE: 'waiting', INCOMPLETE: 'danger', REJECTED: 'danger', INVITED: 'waiting', DECLINED: 'neutral', REVOKED: 'neutral' };

export function ClassChip({ value }) {
  const { C } = useComplianceTexts();
  return <StatusChip tone={CLASS_TONE[value]} data-class={value} className="!whitespace-normal">{C(`class.${value}`)}</StatusChip>;
}
export function StateChip({ value }) {
  const { code } = useComplianceTexts();
  return <StatusChip tone={STATE_TONE[value]} data-state={value} className="!whitespace-normal">{code('state', value)}</StatusChip>;
}

/** Each piece of information a requirement needs, with the state the service found. */
export function NeedList({ needs, fields }) {
  const { C, need, code } = useComplianceTexts();
  return (
    <ul className="space-y-2">
      {needs.map((n) => (
        <li key={n.need} data-need={n.need} data-need-state={n.state} className="flex flex-wrap items-baseline justify-between gap-x-4 border-b border-border-subtle pb-2">
          <span className="min-w-0 text-ui text-fg-primary">{need(n.need, fields)}</span>
          <StatusChip tone={NEED_TONE[n.state]}>{C(`need.${n.state}`)}</StatusChip>
          {(n.detail || n.valid_to) && <span className="basis-full text-caption text-fg-secondary">{n.detail && code('detail', n.detail, { count: n.months })}{n.valid_to && ` ${C('validTo', { date: n.valid_to })}`}</span>}
        </li>))}
    </ul>);
}

export function TextArea({ label, hint, rows = 4, ...props }) {
  return <Field label={label} hint={hint}>{(field) => <textarea {...field} rows={rows} maxLength={4000} className="w-full rounded-control border border-border-strong bg-bg-surface p-3 text-ui text-fg-primary" {...props} />}</Field>;
}

export const Check = ({ label, ...props }) => <label className="flex min-h-[44px] items-center gap-2.5 text-ui text-fg-primary sm:min-h-[40px]"><input type="checkbox" className="h-4 w-4 shrink-0 accent-accent" {...props} />{label}</label>;

/** A second person's statement about one version. The service refuses the author, so the author does not see the form. */
export function ReviewForm({ record, decisions = ['REVIEWED', 'RETURNED'], onDone }) {
  const { C, code } = useComplianceTexts();
  const action = useAction();
  const send = async (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    if (await action.run(() => esgSend('POST', `${API}/records/${record.id}/review`, body), C('review.done'))) onDone();
  };
  return (
    <form onSubmit={send} className="grid gap-3 sm:max-w-lg" data-review-form aria-label={C('review.title')}>
      <p className="text-caption text-fg-secondary">{C('review.note')}</p>
      <Select label={C('review.decision')} name="decision" options={decisions.map((d) => [d, code('state', d)])} />
      <Input label={C('review.comment')} name="comment" required minLength={3} maxLength={2000} />
      <Notice error={action.error} message={action.message} />
      <Button type="submit" className="w-fit" loading={action.busy}>{C('review.send')}</Button>
    </form>);
}

export function Reviews({ items = [] }) {
  const { C, t, code, language } = useComplianceTexts();
  if (!items.length) return <p className="text-ui text-fg-secondary">{C('review.none')}</p>;
  return <ul className="space-y-2 text-ui text-fg-secondary">{items.map((r) => <li key={r.reviewed_at}><span className="font-medium text-fg-primary">{code('state', r.decision)}</span>, {personName(r.reviewed_by, t)}, {formatMoment(r.reviewed_at, language)}: {r.comment}</li>)}</ul>;
}

/** Stored versions of one kind of record, newest first, with review and download of exactly that version. */
export function Versions({ kind, me, can, list, onOpen, openLabel }) {
  const { C, t, language } = useComplianceTexts();
  const action = useAction();
  const [reviewing, setReviewing] = useState(null);
  const items = list.data?.items || [];
  return (
    <Panel title={C(`versions.${kind}`)} description={C('versions.note')}>
      <Notice error={action.error} />
      <Loading state={list} empty={C('versions.none')}>
        <Table caption={C('asTable', { what: C(`versions.${kind}`) })} rows={items} rowProps={(v) => ({ 'data-record': v.kind, 'data-version': v.version })} columns={[
          { key: 'title', label: C('versions.name'), render: (v) => <><span className="font-medium">{v.title}</span><span className="block text-caption text-fg-muted">{C('versions.by', { n: v.version, who: personName(v.created_by, t), when: formatMoment(v.created_at, language) })}</span></> },
          ...(kind === 'PACKAGE' ? [] : [{ key: 'status', label: C('versions.result'), render: (v) => <StateChip value={v.status} /> }]),
          { key: 'state', label: C('review.title'), render: (v) => <StateChip value={v.state} /> },
          { key: 'do', label: C('versions.actions'), hideLabel: true, render: (v) => (
            <div className="flex flex-wrap gap-2 max-sm:justify-end sm:justify-end">
              {onOpen && <Button size="sm" onClick={() => onOpen(v)}>{openLabel}</Button>}
              {can.review && v.state === 'NOT_REVIEWED' && v.created_by !== me && <Button size="sm" onClick={() => setReviewing(v)}>{C('review.title')}</Button>}
              {['json', 'csv'].map((f) => <Button key={f} size="sm" variant="ghost" onClick={() => action.run(() => esgSaveDownload(`${API}/records/${v.id}/export?format=${f}`, `DRAFT-${kind.toLowerCase()}.${f}`))}>{f.toUpperCase()}</Button>)}
            </div>) }]} />
      </Loading>
      {reviewing && <Panel title={`${C('review.title')}: ${reviewing.title}`}><ReviewForm key={reviewing.id} record={reviewing} onDone={() => { setReviewing(null); list.reload(); }} /></Panel>}
    </Panel>);
}
export const useVersions = (kind) => useEsgData(`${API}/records?kind=${kind}&limit=50`);

/** Rows of a nested form. fields: [{ key, type?: number | text | check, options?, when?(row), wide? }]; texts under `form.<key>`. */
export function RowFields({ fields, value, onChange, prefix = 'form' }) {
  const { C } = useComplianceTexts();
  const set = (key, v) => onChange({ ...value, [key]: v });
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {fields.filter((f) => !f.when || f.when(value)).map((f) => {
        const label = C(`${prefix}.${f.label || f.key}`);
        if (f.type === 'check') return <Check key={f.key} label={label} checked={Boolean(value[f.key])} onChange={(e) => set(f.key, e.target.checked)} />;
        if (f.options) return <Select key={f.key} label={label} value={value[f.key] ?? ''} onChange={(e) => set(f.key, e.target.value || null)} options={f.options} />;
        const number = f.type === 'number';
        return <Input key={f.key} label={label} hint={f.hint && C(f.hint)} type={number ? 'number' : f.type === 'date' ? 'date' : 'text'} step={number ? 'any' : undefined} min={number ? 0 : undefined} maxLength={number ? undefined : 200} value={value[f.key] ?? ''}
          onChange={(e) => set(f.key, e.target.value === '' ? null : number ? Number(e.target.value) : e.target.value)} />;
      })}
    </div>);
}

/** A list of such rows with a heading for each, "add" and "remove". */
export function RowList({ title, items, blank, onChange, children, name }) {
  const { C } = useComplianceTexts();
  return (
    <div className="space-y-4">
      {items.map((row, i) => (
        <fieldset key={i} className="min-w-0 space-y-3 border-l-2 border-border-subtle pl-4">
          <legend className="sr-only">{title} {i + 1}</legend>
          <div className="flex items-center justify-between gap-3"><p className="text-ui font-semibold text-fg-primary" aria-hidden="true">{title} {i + 1}{row[name] ? `: ${row[name]}` : ''}</p>
            <Button size="sm" variant="ghost" aria-label={`${C('remove')}: ${title} ${i + 1}`} onClick={() => onChange(items.filter((_, j) => j !== i))}>{C('remove')}</Button></div>
          {children(row, (next) => onChange(items.map((x, j) => (j === i ? next : x))))}
        </fieldset>))}
      <Button size="sm" onClick={() => onChange([...items, structuredClone(blank)])}>{C('add', { what: title })}</Button>
    </div>);
}
