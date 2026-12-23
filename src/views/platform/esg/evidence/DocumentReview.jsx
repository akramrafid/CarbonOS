'use client';

// Split-pane review of one source document: the original on the left (as retained, with its source-region map), the
// extracted values and review controls on the right. Review goes through the existing API, which enforces the
// write permission and refuses changes the period's state does not allow.
import { useState } from 'react';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Panel, StatusBadge, Table, auditText, formatQuantity, personName, useAction, useEsgData } from '../ui';
import { sectionHref } from '../../../../config/workspaceSections';
import DocumentRecord from './DocumentRecord';
import { DownloadOriginal, PreviewStatus, usePagePreview } from './pagePreview';
import SourceRegionMap from './SourceRegionMap';
import { documentName, linkedActivityRecords, modelConfidence, pagesWithBoxes, summarizeValues, valueReviewState } from './evidenceModel';
import { formatMoment } from '../../../../lib/format';

const ExtractionSuggestionsPanel = dynamic(() => import('./ExtractionSuggestionsPanel'), { ssr: false });

// Removes the stored file only. The values, their review history and the ledger keep their record; the server refuses
// when a locked period depends on the file.
function DeleteOriginal({ billId, onDeleted }) {
  const { t } = useTranslation();
  const action = useAction();
  const remove = async () => {
    if (!window.confirm(t('workspace.evidence.deleteConfirm'))) return;
    if (await action.run(() => esgSend('DELETE', `/api/esg/bills/${billId}/document`))) onDeleted();
  };
  return (
    <div className="space-y-1">
      <Button variant="ghost" size="sm" onClick={remove} disabled={action.busy}>{t('workspace.evidence.delete')}</Button>
      <Notice error={action.error} />
    </div>
  );
}

const STATE_TEXT = {
  verified: ['workspace.evidence.stateVerified', 'Verified by a person'],
  awaiting: ['workspace.evidence.stateAwaiting', 'Awaiting review'],
  rejected: ['workspace.evidence.stateRejected', 'Rejected'],
};

function ReviewControls({ value, canWrite, onDone }) {
  const { t } = useTranslation();
  const action = useAction();
  const [form, setForm] = useState({ value: value.value_text || '', unit: value.unit || '', comment: '' });
  if (!canWrite) return <p className="text-caption text-fg-secondary">{t('workspace.evidence.viewOnly', 'Your role can view values but not review them.')}</p>;
  const act = async (verb, body) => {
    if (await action.run(() => esgSend('POST', `/api/esg/bill-values/${value.id}/${verb}`, body), t('workspace.evidence.saved', 'Review saved.'))) onDone();
  };
  return (
    <div className="space-y-3 rounded-surface border border-border-subtle bg-bg-canvas p-3" data-review-controls={value.id}>
      <Notice error={action.error} message={action.message} />
      <div className="grid gap-2 sm:grid-cols-3">
        <Input label={t('workspace.evidence.correctValue', 'Corrected value')} value={form.value} onChange={(e) => setForm((f) => ({ ...f, value: e.target.value }))} />
        <Input label={t('workspace.evidence.unit', 'Unit')} value={form.unit} onChange={(e) => setForm((f) => ({ ...f, unit: e.target.value }))} />
        <Input label={t('workspace.evidence.comment', 'Comment')} value={form.comment} maxLength={2000} onChange={(e) => setForm((f) => ({ ...f, comment: e.target.value }))} />
      </div>
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => act('confirm', { comment: form.comment || undefined })} disabled={action.busy}>{t('workspace.evidence.confirm', 'Confirm as found')}</Button>
        <Button variant="secondary" onClick={() => act('correct', { value: form.value, unit: form.unit || undefined, comment: form.comment || undefined })} disabled={action.busy || !form.value}>
          {t('workspace.evidence.correct', 'Save correction')}
        </Button>
        <Button variant="ghost" onClick={() => act('reject', { comment: form.comment || undefined })} disabled={action.busy}>{t('workspace.evidence.reject', 'Reject')}</Button>
      </div>
    </div>
  );
}

export default function DocumentReview({ billId, facilityNames = {}, canWrite, canReview, onBack, onNewVersion }) {
  const { t, i18n } = useTranslation();
  const bill = useEsgData(`/api/esg/bills/${billId}`);
  const recordId = bill.data?.evidence_document_id;
  const record = useEsgData(recordId ? `/api/esg/evidence-documents/${recordId}` : null);
  const parameters = useEsgData('/api/esg/bill-parameters?status=APPROVED&limit=200');
  const labels = Object.fromEntries((parameters.data?.items || []).map((p) => [p.key, p.definition.labels]));
  const labelOf = (key) => labels[key]?.[i18n.language] || labels[key]?.en || key;
  const values = bill.data?.values || [];
  const pages = pagesWithBoxes(values);
  const [page, setPage] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [highlightRegion, setHighlightRegion] = useState(null);
  const activePage = page ?? pages[0] ?? 1;
  const [previewVersion, setPreviewVersion] = useState(0); // asks the server again after the file is deleted
  const preview = usePagePreview(`/api/esg/bills/${billId}/document`, activePage, previewVersion);
  const linked = useEsgData(bill.data?.posted_at ? `/api/esg/activities?facility_id=${bill.data.facility_id}&limit=200` : null);
  const history = useEsgData(canReview ? `/api/esg/audit-events?entity_id=${billId}&limit=50` : null);
  const summary = summarizeValues(values);
  const selected = values.find((v) => v.id === selectedId) || null;
  const select = (id) => {
    setSelectedId(id);
    setHighlightRegion(null);
    const v = values.find((x) => x.id === id);
    if (v?.page) setPage(Number(v.page));
  };
  const locateSuggestion = (field) => {
    if (!field?.bbox) return;
    setSelectedId(null);
    setHighlightRegion({ page: Number(field.page) || 1, bbox: field.bbox, key: field.parameter_key });
    if (field.page) setPage(Number(field.page));
  };

  if (bill.loading && !bill.data) return <p role="status" className="text-ui text-fg-secondary">{t('workspace.evidence.loadingBill', 'Loading document…')}</p>;
  if (bill.error) return <Panel title={t('workspace.evidence.title', 'Evidence Vault')}><Notice error={bill.error} /><Button variant="secondary" onClick={onBack}>{t('workspace.evidence.back', 'Back to documents')}</Button></Panel>;
  const b = bill.data;
  const facilityName = facilityNames[b.facility_id];
  const changed = () => { bill.reload(); record.reload(); };

  return (
    <div className="space-y-4" data-document-review={billId}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-fg-primary">{documentName(b)}</h2>
          <p className="text-caption text-fg-secondary">
            {facilityName || b.facility_id} · <StatusBadge status={b.status} /> · {t('workspace.evidence.uploadedBy', 'uploaded by')} {personName(b.created_by, t)} · {formatMoment(b.created_at, i18n.language, 'day')}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-4">
          {/* Above the parts that arrive late (page image, suggestions): below them it moved away under the pointer. */}
          {canWrite && !b.posted_at && <Link href={sectionHref('evidence', { view: 'intake', bill: billId })} className="text-ui font-medium text-accent underline underline-offset-4">{t('workspace.evidence.continueIntake')}</Link>}
          <Button variant="secondary" onClick={onBack}>{t('workspace.evidence.back', 'Back to documents')}</Button>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Panel title={t('workspace.evidence.documentPane', 'Document')}>
          <PreviewStatus preview={preview} />
          {(preview.status === 'ready' || pages.length > 0 || highlightRegion) && (
            <SourceRegionMap
              values={values}
              page={activePage}
              pages={pages}
              onPageChange={setPage}
              selectedId={selectedId}
              onSelect={select}
              backdrop={preview.status === 'ready' ? preview : null}
              highlightRegion={highlightRegion}
            />
          )}
          {preview.status !== 'not-retained' && preview.status !== 'loading' && <DownloadOriginal file={`/api/esg/bills/${billId}/document`} filename={documentName(b)} />}
          {canWrite && preview.status !== 'not-retained' && preview.status !== 'loading' && <DeleteOriginal billId={billId} onDeleted={() => { setPreviewVersion((n) => n + 1); record.reload(); }} />}
        </Panel>

        <Panel
          title={t('workspace.evidence.valuesPane', 'Extracted values')}
          description={t('workspace.evidence.valuesDescription', 'A value counts only after a person confirms, corrects or enters it. Model confidence is shown separately and is not verification.')}
        >
          <p className="text-caption text-fg-secondary" data-value-summary>
            {t('workspace.evidence.summary', {
              verified: summary.verified, awaiting: summary.awaiting, rejected: summary.rejected, unmapped: summary.unmapped,
              defaultValue: `${summary.verified} verified · ${summary.awaiting} awaiting review · ${summary.rejected} rejected · ${summary.unmapped} not mapped`,
            })}
          </p>
          <Table narrow stack caption={t('workspace.evidence.valuesPane', 'Extracted values')} rows={values} columns={[
            { key: 'parameter_key', label: t('workspace.evidence.parameter', 'Parameter'), render: (v) => (v.parameter_key ? labelOf(v.parameter_key) : null) || <span className="text-fg-muted">{t('workspace.evidence.unmapped', 'Not mapped')}</span> },
            { key: 'value_text', label: t('workspace.evidence.value', 'Value'), render: (v) => <span className="tabular-nums">{v.unit ? formatQuantity(v.value_text) : v.value_text ?? '—'} {v.unit || ''}{v.raw_text && <span className="block text-caption text-fg-secondary"><span className="sr-only">{t('workspace.evidence.found')}: </span><q>{v.raw_text}</q></span>}</span> },
            ...(values.some((v) => modelConfidence(v) !== null) ? [{ key: 'confidence', label: t('workspace.evidence.modelConfidence', 'Model confidence'), render: (v) => (modelConfidence(v) === null ? '—' : `${modelConfidence(v)}%`) }] : []),
            { key: 'status', label: t('workspace.evidence.review', 'Review'), render: (v) => {
              const s = valueReviewState(v);
              return <span className="text-caption">{t(STATE_TEXT[s.state][0], STATE_TEXT[s.state][1])}</span>;
            } },
            { key: 'select', label: t('workspace.evidence.inspect'), hideLabel: true, render: (v) => (
              <Button variant="link" size="sm" onClick={() => select(v.id)} aria-pressed={v.id === selectedId} aria-label={`${t('workspace.evidence.inspect', 'Inspect')}: ${v.parameter_key ? labelOf(v.parameter_key) : v.raw_text}`}>
                {t('workspace.evidence.inspect', 'Inspect')}
              </Button>
            ) },
          ]} />
          {selected && <ReviewControls key={selected.id} value={selected} canWrite={canWrite} onDone={changed} />}
        </Panel>
      </div>

      {recordId && <DocumentRecord record={record} findings={b.findings} facilityName={facilityName} canWrite={canWrite} canReview={canReview} onChanged={changed} onNewVersion={onNewVersion} />}

      {!b.posted_at && <ExtractionSuggestionsPanel
        billId={billId}
        billStatus={b.status}
        existingValues={values}
        canWrite={canWrite}
        onLocate={locateSuggestion}
        onEntered={changed}
      />}

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title={t('workspace.evidence.linkedTitle', 'Linked ledger records')}>
          {!b.posted_at ? (
            <p className="text-ui text-fg-secondary">{t('workspace.evidence.notPosted', 'Not posted to the ledger yet. Posting happens in the guided intake after values are reviewed.')}</p>
          ) : (
            <>
              <p className="text-caption text-fg-secondary">{t('workspace.evidence.postedBy', 'Posted by')} {personName(b.posted_by, t)} · {formatMoment(b.posted_at, i18n.language, 'day')}</p>
              <ul className="space-y-1 text-ui">
                {linkedActivityRecords(linked.data?.items, billId).map((a) => (
                  <li key={a.id}><Link href={sectionHref('ledger')} className="text-accent underline underline-offset-4">{t(`workspace.activity.${a.activity_type}`)}</Link> <span className="tabular-nums text-fg-secondary">{formatQuantity(a.quantity)} {a.unit}</span> <StatusBadge status={a.status} /></li>
                ))}
              </ul>
            </>
          )}
        </Panel>
        <Panel title={t('workspace.evidence.historyTitle', 'Review history')}>
          {!canReview ? (
            <p className="text-ui text-fg-secondary">{t('workspace.evidence.historyNeedsReview', 'Review history is visible to roles with the review permission.')}</p>
          ) : (
            <ol className="space-y-1 text-caption">
              {(history.data?.items || []).map((e) => (
                <li key={e.id}><span className="text-fg-primary">{auditText(e.action, t)}</span><span className="text-fg-secondary"> · {personName(e.actor_sub, t)} · {formatMoment(e.created_at, i18n.language)}</span></li>
              ))}
              {!history.loading && !(history.data?.items || []).length && <li className="text-fg-secondary">{t('workspace.evidence.noHistory', 'No recorded events for this document.')}</li>}
            </ol>
          )}
        </Panel>
      </div>
    </div>
  );
}
