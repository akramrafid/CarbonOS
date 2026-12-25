'use client';

// The record of one source document: where it is on its way from upload to approval, what the service found, what still
// stops an approval, the decision, and the history. Every word follows from what the service reports; it also enforces
// each rule again (somebody else decides, all values checked, no open finding).
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../../lib/esgApi';
import { formatDates, formatMoment } from '../../../../lib/format';
import { StepFlow } from '../../../../components/ui/StepFlow';
import { Button, Input, Notice, Panel, StatusBadge, auditText, personName, useAction } from '../ui';
import { Finding } from './Finding';
import { documentSteps, isBeingRead } from './evidenceModel';

const ASK_MS = 2000;
const SLOW_ASKS = 30; // a minute

function Decision({ doc, blockers, canWrite, canReview, onChanged, onNewVersion }) {
  const { t } = useTranslation();
  const D = (key, options) => t(`workspace.evidence.doc.${key}`, options);
  const action = useAction();
  const [comment, setComment] = useState('');
  const decide = async (decision) => {
    if (decision === 'archive' && !window.confirm(D('archiveConfirm'))) return;
    const done = await action.run(() => esgSend('POST', `/api/esg/evidence-documents/${doc.id}/${decision}`, { comment: comment.trim() || undefined }));
    if (done) { setComment(''); onChanged(); }
  };
  const open = doc.status === 'NEEDS_REVIEW';
  const mayArchive = canReview && ['APPROVED', 'REJECTED', 'SUPERSEDED'].includes(doc.status);
  const mayReplace = canWrite && onNewVersion && ['APPROVED', 'REJECTED'].includes(doc.status);
  if (!open && !mayArchive && !mayReplace) return null;
  return (
    <div className="space-y-3" data-document-decision>
      <Notice error={action.error} />
      {open && blockers.length > 0 && (
        <div className="space-y-1 text-ui">
          <p className="font-medium text-fg-primary">{D('blockedBecause')}</p>
          <ul className="list-disc space-y-1 pl-5 text-fg-secondary">{blockers.map((code) => <li key={code} data-blocker={code}>{t(`workspace.errors.${code}`)}</li>)}</ul>
        </div>
      )}
      {((open && canReview) || mayArchive) && <Input label={D(open ? 'commentReject' : 'comment')} value={comment} maxLength={2000} onChange={(e) => setComment(e.target.value)} />}
      <div className="flex flex-wrap gap-2">
        {open && canReview && <Button variant="primary" disabled={action.busy || blockers.length > 0} onClick={() => decide('approve')}>{D('approve')}</Button>}
        {open && canReview && <Button disabled={action.busy || !comment.trim()} onClick={() => decide('reject')}>{D('reject')}</Button>}
        {mayReplace && <Button onClick={() => onNewVersion(doc)}>{D('newVersion')}</Button>}
        {mayArchive && <Button variant="ghost" disabled={action.busy} onClick={() => decide('archive')}>{D('archive')}</Button>}
      </div>
    </div>
  );
}

/** `record`: useEsgData of /api/esg/evidence-documents/<id>. `findings`: those of the bill, when it is one. */
export default function DocumentRecord({ record, findings = [], facilityName, canWrite, canReview, onChanged, onNewVersion }) {
  const { t, i18n } = useTranslation();
  const D = (key, options) => t(`workspace.evidence.doc.${key}`, options);
  const { reload } = record;
  const doc = record.data?.document;
  const reading = isBeingRead(doc);
  const [asked, setAsked] = useState(0);
  // While the reading service has the file, ask again; a decided document is never polled.
  useEffect(() => {
    if (!reading) return undefined;
    const timer = setTimeout(() => { reload(); setAsked((n) => n + 1); }, ASK_MS);
    return () => clearTimeout(timer);
  }, [reading, asked, reload]);
  if (!doc) return record.error ? <Notice error={record.error} /> : <p role="status" className="text-ui text-fg-secondary">{t('workspace.evidence.loadingBill')}</p>;

  const all = [...(doc.findings || []), ...findings];
  const blockers = record.data.approval_blockers || [];
  const slow = reading && asked >= SLOW_ASKS;
  const facts = [
    ['type', t(`workspace.evidence.type.${doc.document_type}`)],
    ...(facilityName ? [['facility', facilityName]] : []),
    ['period', doc.period_start && doc.period_end ? formatDates(doc.period_start, doc.period_end, i18n.language) : D('unknown')],
    ['language', D(`languages.${doc.language}`)],
    ['version', `${doc.version}${record.data.newer_version_id ? ` (${D('newerExists')})` : ''}`],
    ['origin', D(`origins.${doc.origin}`)],
    ['sensitivity', D(`sensitivities.${doc.sensitivity}`)],
    ['scan', D(`scans.${doc.scan_status}`)],
    ['file', D(`files.${doc.file_status}`)],
    ...(doc.source_note ? [['sourceNote', doc.source_note]] : []),
    ...(doc.extraction_version ? [['reader', `${doc.extraction_version}${doc.read_ms ? `, ${(doc.read_ms / 1000).toFixed(1)} s` : ''}`]] : []),
    ['hash', doc.sha256 ? <span className="break-all font-mono text-caption">{doc.sha256}</span> : '—'],
  ];
  return (
    <Panel title={D('title')} description={D('description')} actions={<StatusBadge status={doc.status} />} data-evidence-record={doc.id} data-evidence-status={doc.status}>
      <StepFlow columns label={D('title')} steps={documentSteps(doc, blockers).map((s) => ({
        id: s.id, state: s.state, title: D(`steps.${s.id}`), detail: s.detail && D(`stepDetail.${s.detail}`),
        label: s.id === 'decide' && ['APPROVED', 'REJECTED', 'SUPERSEDED', 'ARCHIVED'].includes(doc.status) ? t(`workspace.status.${doc.status}`) : undefined,
      }))} />
      {slow && <p role="status" className="text-ui text-status-warning">{D('readerSlow')}</p>}
      {all.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-ui font-semibold text-fg-primary">{D('findings')}</h3>
          <ul className="space-y-2">{all.map((f, i) => <Finding key={`${f.code}${i}`} finding={f} />)}</ul>
        </div>
      )}
      <Decision doc={doc} blockers={blockers} canWrite={canWrite} canReview={canReview} onChanged={onChanged || reload} onNewVersion={onNewVersion} />
      {doc.reviewed_by && (
        <p className="text-ui text-fg-secondary">{D('decidedBy', { person: personName(doc.reviewed_by, t), when: formatMoment(doc.reviewed_at, i18n.language) })}{doc.review_comment && <q className="ml-1">{doc.review_comment}</q>}</p>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <dl className="grid content-start gap-x-4 gap-y-2 text-ui grid-cols-[auto_minmax(0,1fr)]">
          {facts.map(([key, value]) => (
            <div key={key} className="contents"><dt className="text-fg-secondary">{D(`fact.${key}`)}</dt><dd className="min-w-0 break-words text-fg-primary">{value}</dd></div>
          ))}
        </dl>
        <section aria-label={D('history')} className="min-w-0">
          <h3 className="mb-2 text-ui font-semibold text-fg-primary">{D('history')}</h3>
          <ol className="space-y-1.5 text-caption">
            {(record.data.history || []).map((e) => (
              <li key={e.id}><span className="text-fg-primary">{auditText(e.action, t)}</span><span className="text-fg-secondary"> · {personName(e.actor_sub, t)} · {formatMoment(e.created_at, i18n.language)}</span>{e.comment && <q className="block text-fg-secondary">{e.comment}</q>}</li>
            ))}
          </ol>
        </section>
      </div>
    </Panel>
  );
}
