'use client';

// A source document: the original next to the text that was read from it, and its record. The text is
// quoted as read, in the document's own language, and is never translated.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button, Notice, Panel, StatusBadge, useEsgData } from '../ui';
import DocumentRecord from './DocumentRecord';
import { DownloadOriginal, PreviewStatus, usePagePreview } from './pagePreview';
import SourceRegionMap from './SourceRegionMap';

function Original({ id, filename, page, onPage }) {
  const { t } = useTranslation();
  const file = `/api/esg/evidence-documents/${id}/file`;
  const preview = usePagePreview(file, page);
  return (
    <Panel title={t('workspace.evidence.documentPane')}>
      <PreviewStatus preview={preview} />
      {preview.status === 'ready' && <SourceRegionMap values={[]} page={page} pages={[page]} onPageChange={onPage} onSelect={() => {}} backdrop={preview} plain />}
      {preview.status !== 'not-retained' && preview.status !== 'loading' && <DownloadOriginal file={file} filename={filename} />}
    </Panel>
  );
}

export default function TextDocument({ documentId, facilityNames = {}, canWrite, canReview, firstPage = 1, onBack, onOpenBill, onNewVersion }) {
  const { t } = useTranslation();
  const D = (key, options) => t(`workspace.evidence.doc.${key}`, options);
  const record = useEsgData(`/api/esg/evidence-documents/${documentId}`);
  const [page, setPage] = useState(firstPage);
  const doc = record.data?.document;
  const pages = record.data?.text || [];
  const back = <Button onClick={onBack}>{t('workspace.evidence.back')}</Button>;
  if (record.error) return <div className="space-y-3"><Notice error={record.error} />{back}</div>;
  if (!doc) return <p role="status" className="text-ui text-fg-secondary">{t('workspace.evidence.loadingBill')}</p>;
  const shown = pages.find((p) => p.page === page);
  return (
    <div className="space-y-6" data-text-document={documentId}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <h2 className="break-all text-lg font-bold text-fg-primary">{doc.filename || D('noFile')}</h2>
          <p className="text-caption text-fg-secondary">{t(`workspace.evidence.type.${doc.document_type}`)} · <StatusBadge status={doc.status} /></p>
        </div>
        <div className="flex flex-wrap gap-2">
          {doc.bill_id && <Button variant="primary" onClick={() => onOpenBill(doc.bill_id)}>{D('openValues')}</Button>}
          {back}
        </div>
      </div>
      <DocumentRecord record={record} facilityName={facilityNames[doc.facility_id]} canWrite={canWrite} canReview={canReview} onNewVersion={onNewVersion} />
      {/* Until a bill is approved its values are checked on their own page; afterwards the Copilot cites its text. */}
      {doc.sha256 && (!doc.bill_id || doc.status === 'APPROVED') && (
        <div className="grid gap-6 xl:grid-cols-2">
          <Original id={documentId} filename={doc.filename} page={page} onPage={setPage} />
          <Panel title={D('textTitle')} description={D('textDescription')}>
            {pages.length > 1 && (
              <div className="flex flex-wrap items-center gap-2">
                <Button size="sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>{t('workspace.evidence.previous')}</Button>
                <span className="text-caption tabular-nums text-fg-secondary">{D('pageOf', { page, total: pages.length })}</span>
                <Button size="sm" disabled={page >= pages.length} onClick={() => setPage(page + 1)}>{t('workspace.evidence.next')}</Button>
              </div>
            )}
            {shown?.damaged && <p className="text-ui text-status-warning">{t('workspace.evidence.finding.TEXT_DAMAGED')}</p>}
            {shown?.text ? (
              <blockquote lang={doc.language === 'bn' ? 'bn' : undefined} className="whitespace-pre-wrap break-words rounded-surface border border-border-subtle bg-bg-surface p-4 text-ui text-fg-primary" data-read-text>{shown.text}</blockquote>
            ) : <p className="text-ui text-fg-secondary">{D(shown?.state === 'blank' ? 'pageBlank' : 'pageNoText')}</p>}
          </Panel>
        </div>
      )}
    </div>
  );
}
