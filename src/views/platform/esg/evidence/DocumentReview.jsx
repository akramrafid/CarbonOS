'use client';

// Split-pane review of one source document: the original on the left (as retained, with its source-region map), the
// extracted values and review controls on the right. Review goes through the existing API, which enforces the
// write permission and refuses changes the period's state does not allow.
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { esgDownloadBlob, esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Panel, Table, useAction, useEsgData } from '../ui';
import { sectionHref } from '../../../../config/workspaceSections';
import SourceRegionMap from './SourceRegionMap';
import { linkedActivityRecords, modelConfidence, pagesWithBoxes, summarizeValues, valueReviewState } from './evidenceModel';

function DocumentPreview({ billId, filename }) {
  const { t } = useTranslation();
  const [state, setState] = useState({ loading: true, url: null, error: null });
  useEffect(() => {
    let live = true;
    let url = null;
    esgDownloadBlob(`/api/esg/bills/${billId}/document`).then(
      ({ blob }) => {
        if (!live) return;
        // A blob: URL renders with this page's origin, so only a declared PDF is previewed, re-wrapped as a PDF so the
        // bytes cannot be shown as HTML or SVG; anything else is offered as a download only.
        if (blob.type !== 'application/pdf') {
          setState({ loading: false, url: null, error: 'not-previewable' });
          return;
        }
        url = URL.createObjectURL(new Blob([blob], { type: 'application/pdf' }));
        setState({ loading: false, url, error: null });
      },
      (err) => { if (live) setState({ loading: false, url: null, error: err?.status === 404 ? 'not-retained' : (err?.message || 'error') }); },
    );
    return () => { live = false; if (url) URL.revokeObjectURL(url); };
  }, [billId]);

  if (state.loading) return <p role="status" className="text-sm text-fg-secondary">{t('workspace.evidence.loadingDocument', 'Loading the original document…')}</p>;
  if (state.error === 'not-retained') return <p className="rounded-lg border border-dashed border-border-subtle p-4 text-sm text-fg-secondary">{t('workspace.evidence.notRetained', 'The original document is not retained for this record. The extracted values and their source regions are still listed.')}</p>;
  if (state.error === 'not-previewable') return <p className="rounded-lg border border-dashed border-border-subtle p-4 text-sm text-fg-secondary">{t('workspace.evidence.notPreviewable', 'This document type cannot be previewed here. The extracted values and their source regions are still listed.')}</p>;
  if (state.error) return <p role="alert" className="text-sm text-status-danger">{state.error}</p>;
  return (
    <div className="space-y-2">
      <iframe title={t('workspace.evidence.originalTitle', { name: filename || 'document', defaultValue: `Original document: ${filename || 'document'}` })} src={state.url} className="h-[480px] w-full rounded-lg border border-border-subtle bg-bg-canvas" />
      <a href={state.url} download={filename || 'document.pdf'} className="inline-flex min-h-[44px] items-center text-xs font-semibold text-accent underline-offset-4 hover:underline">
        {t('workspace.evidence.download', 'Download original')}
      </a>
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
  if (!canWrite) return <p className="text-xs text-fg-secondary">{t('workspace.evidence.viewOnly', 'Your role can view values but not review them.')}</p>;
  const act = async (verb, body) => {
    if (await action.run(() => esgSend('POST', `/api/esg/bill-values/${value.id}/${verb}`, body), t('workspace.evidence.saved', 'Review saved.'))) onDone();
  };
  return (
    <div className="space-y-3 rounded-xl border border-border-subtle bg-bg-canvas p-3" data-review-controls={value.id}>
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

export default function DocumentReview({ billId, facilityName, canWrite, canReview, onBack }) {
  const { t } = useTranslation();
  const bill = useEsgData(`/api/esg/bills/${billId}`);
  const values = bill.data?.values || [];
  const pages = pagesWithBoxes(values);
  const [page, setPage] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const activePage = page ?? pages[0] ?? 1;
  const linked = useEsgData(bill.data?.posted_at ? `/api/esg/activities?facility_id=${bill.data.facility_id}&limit=200` : null);
  const history = useEsgData(canReview ? `/api/esg/audit-events?entity_id=${billId}&limit=50` : null);
  const summary = summarizeValues(values);
  const selected = values.find((v) => v.id === selectedId) || null;
  const select = (id) => {
    setSelectedId(id);
    const v = values.find((x) => x.id === id);
    if (v?.page) setPage(Number(v.page));
  };

  if (bill.loading && !bill.data) return <p role="status" className="text-sm text-fg-secondary">{t('workspace.evidence.loadingBill', 'Loading document…')}</p>;
  if (bill.error) return <Panel title={t('workspace.evidence.title', 'Evidence Vault')}><Notice error={bill.error} /><Button variant="secondary" onClick={onBack}>{t('workspace.evidence.back', 'Back to documents')}</Button></Panel>;
  const b = bill.data;

  return (
    <div className="space-y-4" data-document-review={billId}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-fg-primary">{b.filename || b.id}</h2>
          <p className="text-xs text-fg-secondary">
            {facilityName || b.facility_id} · {b.status} · {t('workspace.evidence.uploadedBy', 'uploaded by')} {b.created_by} · {String(b.created_at).slice(0, 10)}
            {b.document_sha256 ? <span className="font-mono"> · SHA-256 {b.document_sha256.slice(0, 12)}…</span> : null}
          </p>
        </div>
        <Button variant="secondary" onClick={onBack}>{t('workspace.evidence.back', 'Back to documents')}</Button>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Panel title={t('workspace.evidence.documentPane', 'Document')}>
          <DocumentPreview billId={billId} filename={b.filename} />
          {pages.length > 0 && (
            <SourceRegionMap values={values} page={activePage} pages={pages} onPageChange={setPage} selectedId={selectedId} onSelect={select} />
          )}
        </Panel>

        <Panel
          title={t('workspace.evidence.valuesPane', 'Extracted values')}
          description={t('workspace.evidence.valuesDescription', 'A value counts only after a person confirms, corrects or enters it. Model confidence is shown separately and is not verification.')}
        >
          <p className="text-xs text-fg-secondary" data-value-summary>
            {t('workspace.evidence.summary', {
              verified: summary.verified, awaiting: summary.awaiting, rejected: summary.rejected, unmapped: summary.unmapped,
              defaultValue: `${summary.verified} verified · ${summary.awaiting} awaiting review · ${summary.rejected} rejected · ${summary.unmapped} not mapped`,
            })}
          </p>
          <Table caption={t('workspace.evidence.valuesPane', 'Extracted values')} rows={values} columns={[
            { key: 'parameter_key', label: t('workspace.evidence.parameter', 'Parameter'), render: (v) => v.parameter_key || <span className="text-fg-muted">{t('workspace.evidence.unmapped', 'Not mapped')}</span> },
            { key: 'raw_text', label: t('workspace.evidence.found', 'Found in document'), render: (v) => <q className="text-xs">{v.raw_text || '—'}</q> },
            { key: 'value_text', label: t('workspace.evidence.value', 'Value'), render: (v) => <span className="font-mono tabular-nums">{v.value_text ?? '—'} {v.unit || ''}</span> },
            { key: 'confidence', label: t('workspace.evidence.modelConfidence', 'Model confidence'), render: (v) => (modelConfidence(v) === null ? '—' : `${modelConfidence(v)}%`) },
            { key: 'status', label: t('workspace.evidence.review', 'Review'), render: (v) => {
              const s = valueReviewState(v);
              return <span className="text-xs">{t(STATE_TEXT[s.state][0], STATE_TEXT[s.state][1])}<span className="block font-mono text-[10px] text-fg-muted">{s.status}</span></span>;
            } },
            { key: 'select', label: '', render: (v) => (
              <Button variant="link" size="sm" onClick={() => select(v.id)} aria-pressed={v.id === selectedId}>
                {t('workspace.evidence.inspect', 'Inspect')}
              </Button>
            ) },
          ]} />
          {selected && <ReviewControls key={selected.id} value={selected} canWrite={canWrite} onDone={bill.reload} />}
        </Panel>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title={t('workspace.evidence.linkedTitle', 'Linked ledger records')}>
          {!b.posted_at ? (
            <p className="text-sm text-fg-secondary">{t('workspace.evidence.notPosted', 'Not posted to the ledger yet. Posting happens in the guided intake after values are reviewed.')}</p>
          ) : (
            <>
              <p className="text-xs text-fg-secondary">{t('workspace.evidence.postedBy', 'Posted by')} {b.posted_by} · {String(b.posted_at).slice(0, 10)}</p>
              <ul className="space-y-1 text-sm">
                {linkedActivityRecords(linked.data?.items, billId).map((a) => (
                  <li key={a.id}><Link href={sectionHref('ledger')} className="text-accent underline-offset-4 hover:underline">{a.activity_type}</Link> <span className="font-mono text-xs text-fg-secondary">{a.quantity} {a.unit} · {a.status}</span></li>
                ))}
              </ul>
            </>
          )}
        </Panel>
        <Panel title={t('workspace.evidence.historyTitle', 'Review history')}>
          {!canReview ? (
            <p className="text-sm text-fg-secondary">{t('workspace.evidence.historyNeedsReview', 'Review history is visible to roles with the review permission.')}</p>
          ) : (
            <ol className="space-y-1 text-xs">
              {(history.data?.items || []).map((e) => (
                <li key={e.id}><span className="font-mono text-fg-primary">{e.action}</span><span className="text-fg-secondary"> · {e.actor_sub} · {String(e.created_at).replace('T', ' ').slice(0, 19)}</span></li>
              ))}
              {!history.loading && !(history.data?.items || []).length && <li className="text-fg-secondary">{t('workspace.evidence.noHistory', 'No recorded events for this document.')}</li>}
            </ol>
          )}
        </Panel>
      </div>
    </div>
  );
}
