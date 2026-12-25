'use client';

// One flag: what was recorded, what was expected, why the rule fired, which records are behind it, and what people did.
// Acting on a flag changes the flag only. The record itself is corrected in the ledger, with its own approval.
import { useRef, useState } from 'react';
import Link from 'next/link';
import { sectionHref } from '../../../../config/workspaceSections';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { TimeChart } from '../../../../components/ui/charts/TimeChart';
import { esgSend } from '../../../../lib/esgApi';
import { formatMoment, formatMonths, formatQuantity } from '../../../../lib/format';
import { Button, Field, Loading, Notice, Select, personName, useAction, useEsgData } from '../ui';
import { SEVERITY_TONE, STATE_TONE, about, alertRows, recorded, shownUnit, whyValues } from './climateModel';
import { useClimateTexts } from './texts';

const NEEDS_NOTE = ['comment', 'resolve', 'dismiss', 'reopen'];

export default function AlertDrawer({ id, can, names, onClose, onChanged }) {
  const { C, month, activity } = useClimateTexts();
  const found = useEsgData(`/api/esg/climate/alerts/${id}`);
  const a = found.data?.alert;
  return (
    <EvidenceDrawer onClose={onClose} data-alert-drawer title={a ? C(`alerts.rule.${a.rule}`) : C('alertsTab')}
      subtitle={a && `${activity(a.activity_type)}, ${names[a.facility_id] || a.facility_id}, ${month(a.month)}`}>
      <Loading tall state={found}>
        {a && <Alert {...{ found: found.data, a, can, reload: () => { found.reload(); onChanged(); } }} />}
      </Loading>
    </EvidenceDrawer>
  );
}

function Alert({ found, a, can, reload }) {
  const { t, C, language, month, activity } = useClimateTexts();
  const L = (key, options) => C(`alert.${key}`, options);
  const u = shownUnit(a.unit);
  const values = whyValues(a, (s) => (s ? C(`status.${s}`) : '—'));
  const share = a.details?.difference_from_expected;
  const rows = alertRows(found.series, a).map((r) => ({ ...r, missing: r.status !== 'usable' }));
  const range = a.expected_low !== null && a.expected_high !== null ? L('between', { low: about(a.expected_low, a.unit), high: `${about(a.expected_high, a.unit)} ${u}` })
    : a.expected_high !== null ? L('upTo', { high: `${about(a.expected_high, a.unit)} ${u}` }) : a.expected !== null ? `≈ ${about(a.expected, a.unit)} ${u}` : L('notEstimated');
  const say = (r) => `${month(r.month)}: ${r.missing ? C(`status.${r.status}`) : `${recorded(r.value, a.unit)} ${u}`}${r.flagged ? `. ${C('chart.expected')}: ${range}` : ''}`;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-x-5 gap-y-1">
        <StatusChip tone={STATE_TONE[a.status]} data-alert-status={a.status}>{C(`alerts.st.${a.status}`)}</StatusChip>
        <StatusChip tone={SEVERITY_TONE[a.severity]}>{C('alerts.severity')}: {C(`alerts.sev.${a.severity}`)}</StatusChip>
        <span className="text-ui text-fg-secondary">{C(`alerts.cat.${a.category}`)}</span>
      </div>
      <EvidenceSection title={L('facts')}>
        <p className="text-ui text-fg-primary" data-alert-why>{C(`alerts.why.${a.rule}`, values)}</p>
        <FactList>
          <Fact label={C('alerts.observed')}>{a.observed === null ? C('alerts.nothing') : `${recorded(a.observed, a.unit)} ${u}`}</Fact>
          <Fact label={C('alerts.expected')}>{range}</Fact>
          {Number.isFinite(share) && <Fact label={L('difference')}>{share > 0 ? '+' : '−'}{formatQuantity(Math.round(Math.abs(share) * 100))} %</Fact>}
          <Fact label="Scope">{/^[123]$/.test(a.scope) ? L('scopeOf', { scope: a.scope }) : L('memo')}</Fact>
        </FactList>
      </EvidenceSection>
      <EvidenceSection title={L('nextTitle')}>
        <p className="text-ui text-fg-primary">{C(`alerts.next.${a.rule}`)}</p>
        <p className="text-ui text-fg-secondary">{L('correct')}</p>
      </EvidenceSection>
      <Actions {...{ a, found, can, reload, L }} />
      <EvidenceSection title={L('series')}>
        <TimeChart title={activity(a.activity_type)} unit={u} rows={rows} scope={Number(a.scope) || 2} monthText={month} format={(v) => about(v, a.unit)} describe={say}
          words={{ ...Object.fromEntries(['recorded', 'missing', 'expected'].map((k) => [k, C(`chart.${k}`)])), axis: (from) => C('chart.axis', { from }) }}
          summary={C('chart.summaryPast', { recorded: rows.filter((r) => !r.missing).length })} source={C('chart.declinedSource')}>
          <details className="text-ui">
            <summary className="w-fit cursor-pointer py-2 font-medium text-accent">{C('chart.table')}</summary>
            <ul className="divide-y divide-border-subtle tabular-nums">{rows.map((r) => <li key={r.month} className="py-1">{say(r)}</li>)}</ul>
          </details>
        </TimeChart>
      </EvidenceSection>
      <EvidenceSection title={L('records')}>
        {found.records.length === 0 ? <p className="text-ui text-fg-secondary">{L('noRecords')}</p> : (
          <ul className="space-y-2 text-ui">
            {found.records.slice(0, 20).map((r) => (
              <li key={r.id} className="border-l-2 border-border-strong pl-3">
                <span className="text-fg-primary">{formatMonths(r.activity_start, r.activity_end, language)}: {formatQuantity(r.quantity)} {r.unit}</span>
                <span className="block text-caption text-fg-secondary">{[r.meter_ref, r.source_ref, personName(r.created_by, t)].filter(Boolean).join(', ')}</span>
                {r.source_document_id && <Link href={sectionHref('evidence', { doc: r.source_document_id })} className="text-caption text-accent underline underline-offset-4">{L('document')}</Link>}
              </li>))}
          </ul>)}
        <Link href={sectionHref('ledger', { facility: a.facility_id })} className="inline-flex min-h-[44px] items-center text-ui font-semibold text-accent underline underline-offset-4 sm:min-h-0">{L('openRecords')}</Link>
      </EvidenceSection>
      <EvidenceSection title={L('history')} data-alert-history>
        {found.history.length === 0 ? <p className="text-ui text-fg-secondary">{L('noHistory')}</p> : (
          <ol className="space-y-2 text-ui">{found.history.map((e) => (
            <li key={e.id}><span className="text-fg-primary">{personName(e.actor_sub, t)} {L(`did.${e.action.split('.')[1]}`)}</span> <span className="text-caption text-fg-muted">{formatMoment(e.created_at, language)}</span>
              {e.comment && <span className="block text-fg-secondary">{e.comment}</span>}</li>))}</ol>)}
      </EvidenceSection>
      <EvidenceSection title={L('limits')}>
        <p className="text-ui text-fg-secondary">{L('limitsText')}</p>
        <FactList>
          <Fact label={L('detected')}>{formatMoment(a.detected_at, language)}</Fact>
          <Fact label={L('rule')}><span className="break-all font-mono text-caption">{a.rules_version}</span></Fact>
          <Fact wide label={C('drawer.origin')}>{C(`drawer.${a.data_origin}`)}</Fact>
          <Fact wide label={L('fingerprint')}><span className="break-all font-mono text-caption">{a.data_sha256}</span></Fact>
        </FactList>
      </EvidenceSection>
    </div>
  );
}

/** What this person may do now. The service decides again: who entered a record cannot close a flag about it. */
function Actions({ a, found, can, reload, L }) {
  const { t } = useClimateTexts();
  const [note, setNote] = useState('');
  const [document, setDocument] = useState('');
  const field = useRef(null);
  const action = useAction();
  const works = can.write || can.review;
  const documents = useEsgData(works ? '/api/esg/evidence-documents?status=APPROVED&limit=100' : null);
  if (!works) return <p className="text-ui text-fg-secondary">{L('readOnly')}</p>;
  const to = found.allowed;
  const closed = ['RESOLVED', 'DISMISSED'].includes(a.status);
  const verbs = [
    to.includes('OPEN') && !closed && a.status === 'DETECTED' && 'acknowledge', to.includes('INVESTIGATING') && 'investigate', 'comment',
    ...(can.review ? [to.includes('RESOLVED') && 'resolve', to.includes('DISMISSED') && 'dismiss', closed && 'reopen'] : []),
  ].filter(Boolean);
  const act = async (verb) => {
    if (NEEDS_NOTE.includes(verb) && !note.trim()) { field.current.reportValidity(); field.current.focus(); return; }
    const body = { comment: note.trim() || undefined, evidence_document_id: document || undefined };
    if (await action.run(() => esgSend('POST', `/api/esg/climate/alerts/${a.id}/${verb}`, body), L('updated'))) { setNote(''); setDocument(''); reload(); }
  };
  return (
    <EvidenceSection title={L('actions')} data-alert-actions>
      {(a.assigned_to || a.closed_by) && (
        <FactList>
          <Fact label={L('assigned')}>{a.assigned_to ? personName(a.assigned_to, t) : L('nobody')}</Fact>
          {a.closed_by && <Fact label={L('closed')}>{personName(a.closed_by, t)}</Fact>}
          {a.close_reason && <Fact wide label={L('reason')}>{a.close_reason}</Fact>}
        </FactList>)}
      <Field label={L('comment')} hint={L('commentHint')}>
        {(props) => <textarea {...props} ref={field} required rows={2} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)}
          className="w-full rounded-control border border-border-strong bg-bg-surface px-3 py-2 text-ui text-fg-primary" />}
      </Field>
      {documents.data?.items?.length > 0 && <Select label={L('evidence')} value={document} onChange={(e) => setDocument(e.target.value)}
        options={[['', L('noEvidence')], ...documents.data.items.map((d) => [d.id, d.title || d.original_filename || d.id])]} />}
      <div className="flex flex-wrap gap-2">
        {verbs.map((verb) => <Button key={verb} size="sm" disabled={action.busy} data-act={verb} onClick={() => act(verb)}>{L(verb === 'comment' ? 'addComment' : verb)}</Button>)}
      </div>
      <p className="text-caption text-fg-secondary">{L('otherCloses')}</p>
      <Notice error={action.error} message={action.message} />
    </EvidenceSection>
  );
}
