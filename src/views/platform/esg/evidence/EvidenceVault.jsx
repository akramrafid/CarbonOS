'use client';

// Evidence Vault register: every source document of this organisation, with its place between upload and approval.
// A bill opens its values next to the original; any other document opens the text that was read from it.
import { useState } from 'react';
import dynamic from 'next/dynamic';
import { useTranslation } from 'react-i18next';
import { Button, Loading, Panel, Select, StatusBadge, Table, personName, useEsgData } from '../ui';
import { DOCUMENT_STATUSES, DOCUMENT_TYPES, documentName } from './evidenceModel';
import { formatMoment } from '../../../../lib/format';

const DocumentReview = dynamic(() => import('./DocumentReview'), { ssr: false });
const TextDocument = dynamic(() => import('./TextDocument'), { ssr: false });
const DocumentUpload = dynamic(() => import('./DocumentUpload'), { ssr: false });

const PAGE = 25;

export default function EvidenceVault({ facilities = [], canWrite, canReview, onGuided, billId = null, documentId = null, page = 1, onOpen }) {
  const { t, i18n } = useTranslation();
  const [filters, setFilters] = useState({ facility_id: '', status: '', document_type: '' });
  const [offset, setOffset] = useState(0);
  const [upload, setUpload] = useState(null); // null: closed; { replaces }: open, for a new document or a newer version
  const facilityNames = Object.fromEntries(facilities.map((f) => [f.id, f.name]));
  const params = new URLSearchParams({ limit: String(PAGE), offset: String(offset), ...Object.fromEntries(Object.entries(filters).filter(([, v]) => v)) });
  const documents = useEsgData(`/api/esg/evidence-documents?${params}`);
  const rows = documents.data?.items || [];
  const total = documents.data?.total ?? rows.length;
  const back = () => { onOpen({}); documents.reload(); };
  const newVersion = (doc) => { setUpload({ replaces: doc }); onOpen({}); };

  if (billId) {
    return <DocumentReview billId={billId} facilityNames={facilityNames} canWrite={canWrite} canReview={canReview} onBack={back} onNewVersion={newVersion} />;
  }
  if (documentId) {
    return <TextDocument key={documentId} documentId={documentId} facilityNames={facilityNames} canWrite={canWrite} canReview={canReview} firstPage={page}
      onBack={back} onOpenBill={(id) => onOpen({ bill: id })} onNewVersion={newVersion} />;
  }
  if (upload) {
    return <DocumentUpload facilities={facilities} replaces={upload.replaces} onCancel={() => setUpload(null)} onGuided={onGuided}
      onDone={(id) => { setUpload(null); onOpen({ doc: id }); }} />;
  }

  const filter = (key) => (e) => { setFilters((f) => ({ ...f, [key]: e.target.value })); setOffset(0); };
  const showing = { from: offset + 1, to: Math.min(offset + rows.length, total), total };

  return (
    <Panel
      title={t('workspace.evidence.registerTitle', 'Source documents')}
      description={t('workspace.evidence.registerDescription')}
      actions={canWrite ? <Button variant="secondary" onClick={() => setUpload({ replaces: null })}>{t('workspace.evidence.upload', 'Upload a document')}</Button> : null}
    >
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" role="group" aria-label={t('workspace.evidence.filters', 'Document filters')}>
        <Select label={t('workspace.evidence.facility', 'Facility')} value={filters.facility_id} onChange={filter('facility_id')}
          options={[['', t('workspace.evidence.allFacilities', 'All facilities')], ...facilities.map((f) => [f.id, f.name])]} />
        <Select label={t('workspace.evidence.doc.fact.type')} value={filters.document_type} onChange={filter('document_type')}
          options={[['', t('workspace.evidence.doc.allTypes')], ...DOCUMENT_TYPES.map((id) => [id, t(`workspace.evidence.type.${id}`)])]} />
        <Select label={t('workspace.evidence.status', 'Status')} value={filters.status} onChange={filter('status')}
          options={[['', t('workspace.evidence.allStatuses', 'All statuses')], ...DOCUMENT_STATUSES.map((s) => [s, t(`workspace.status.${s}`)])]} />
      </div>
      <Loading state={documents} empty={t('workspace.evidence.empty', 'No documents yet. Upload a utility bill or source document to start.')}>
        <Table caption={t('workspace.evidence.registerTitle', 'Source documents')} rows={rows} columns={[
          { key: 'filename', label: t('workspace.evidence.document', 'Document'), render: (d) => <><span className="break-all">{documentName(d)}</span><span className="block text-caption text-fg-secondary">{t(`workspace.evidence.type.${d.document_type}`)}</span></> },
          { key: 'facility_id', label: t('workspace.evidence.facility', 'Facility'), render: (d) => facilityNames[d.facility_id] || t('workspace.evidence.doc.wholeOrganisation') },
          { key: 'status', label: t('workspace.evidence.status', 'Status'), render: (d) => <StatusBadge status={d.status} /> },
          { key: 'created_at', label: t('workspace.evidence.uploaded', 'Uploaded'), render: (d) => <span className="text-caption">{formatMoment(d.created_at, i18n.language, 'day')}, {personName(d.uploaded_by, t)}</span> },
          { key: 'posted_at', label: t('workspace.evidence.posted', 'Posted to ledger'), render: (d) => (d.posted_at ? <span className="text-caption">{formatMoment(d.posted_at, i18n.language, 'day')}</span> : <span className="text-caption text-fg-muted">{d.bill_id ? t('workspace.evidence.notYet', 'Not yet') : '—'}</span>) },
          { key: 'open', label: '', render: (d) => (
            <Button variant="link" size="sm" onClick={() => onOpen(d.bill_id ? { bill: d.bill_id } : { doc: d.id })} aria-label={t('workspace.evidence.openFor', { name: documentName(d) })}>
              {t('workspace.evidence.open', 'Review')}
            </Button>
          ) },
        ]} />
        {total > PAGE && (
          <div className="flex flex-wrap items-center justify-between gap-2 pt-3 text-caption text-fg-secondary">
            <span>{t('workspace.evidence.showing', showing)}</span>
            <div className="flex gap-2">
              <Button variant="secondary" size="sm" disabled={offset === 0} onClick={() => setOffset((o) => Math.max(0, o - PAGE))}>{t('workspace.evidence.previous', 'Previous page')}</Button>
              <Button variant="secondary" size="sm" disabled={offset + rows.length >= total} onClick={() => setOffset((o) => o + PAGE)}>{t('workspace.evidence.next', 'Next page')}</Button>
            </div>
          </div>
        )}
      </Loading>
    </Panel>
  );
}
