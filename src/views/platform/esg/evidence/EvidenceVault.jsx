'use client';

// Evidence Vault register: every source document uploaded to this organisation, with its review and posting state.
// Opening one shows the split-pane review. Uploading happens in the guided intake, which keeps its safeguards.
import { useState } from 'react';
import dynamic from 'next/dynamic';
import { useTranslation } from 'react-i18next';
import { Button, Loading, Panel, Select, StatusBadge, Table, personName, useEsgData } from '../ui';
import { documentName } from './evidenceModel';
import { formatMoment } from '../../../../lib/format';

const DocumentReview = dynamic(() => import('./DocumentReview'), { ssr: false });

const PAGE = 25;

export default function EvidenceVault({ facilities = [], canWrite, canReview, onUpload, openId = null, onOpen }) {
  const { t, i18n } = useTranslation();
  const [filters, setFilters] = useState({ facility: '', status: '' });
  const [offset, setOffset] = useState(0);
  const facilityName = Object.fromEntries(facilities.map((f) => [f.id, f.name]));
  const params = new URLSearchParams({ limit: String(PAGE), offset: String(offset) });
  if (filters.facility) params.set('facility_id', filters.facility);
  if (filters.status) params.set('status', filters.status);
  const bills = useEsgData(`/api/esg/bills?${params}`);
  const rows = bills.data?.items || [];
  const total = bills.data?.total ?? rows.length;
  const statuses = [...new Set(rows.map((b) => b.status).filter(Boolean))];

  if (openId) {
    const bill = rows.find((b) => b.id === openId);
    return (
      <DocumentReview
        billId={openId}
        facilityName={facilityName[bill?.facility_id]}
        canWrite={canWrite}
        canReview={canReview}
        onBack={() => { onOpen(null); bills.reload(); }}
      />
    );
  }

  const filter = (key) => (e) => { setFilters((f) => ({ ...f, [key]: e.target.value })); setOffset(0); };

  return (
    <Panel
      title={t('workspace.evidence.registerTitle', 'Source documents')}
      description={t('workspace.evidence.registerDescription', 'Bills and source documents uploaded to this organisation. Each keeps its file hash; open one to review its extracted values against the original.')}
      actions={canWrite ? <Button variant="secondary" onClick={onUpload}>{t('workspace.evidence.upload', 'Upload a document')}</Button> : null}
    >
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" role="group" aria-label={t('workspace.evidence.filters', 'Document filters')}>
        <Select label={t('workspace.evidence.facility', 'Facility')} value={filters.facility} onChange={filter('facility')}
          options={[['', t('workspace.evidence.allFacilities', 'All facilities')], ...facilities.map((f) => [f.id, f.name])]} />
        <Select label={t('workspace.evidence.status', 'Status')} value={filters.status} onChange={filter('status')}
          options={[['', t('workspace.evidence.allStatuses', 'All statuses')], ...statuses.map((s) => [s, t(`workspace.status.${s}`, s)])]} />
      </div>
      <Loading state={bills} empty={t('workspace.evidence.empty', 'No documents yet. Upload a utility bill or source document to start.')}>
        <Table caption={t('workspace.evidence.registerTitle', 'Source documents')} rows={rows} columns={[
          { key: 'filename', label: t('workspace.evidence.document', 'Document'), render: (b) => <span className="break-all">{documentName(b)}</span> },
          { key: 'facility_id', label: t('workspace.evidence.facility', 'Facility'), render: (b) => facilityName[b.facility_id] || b.facility_id },
          { key: 'status', label: t('workspace.evidence.status', 'Status'), render: (b) => <StatusBadge status={b.status} /> },
          { key: 'created_at', label: t('workspace.evidence.uploaded', 'Uploaded'), render: (b) => <span className="text-caption">{formatMoment(b.created_at, i18n.language, 'day')}, {personName(b.created_by, t)}</span> },
          { key: 'posted_at', label: t('workspace.evidence.posted', 'Posted to ledger'), render: (b) => (b.posted_at ? <span className="text-caption">{formatMoment(b.posted_at, i18n.language, 'day')}</span> : <span className="text-caption text-fg-muted">{t('workspace.evidence.notYet', 'Not yet')}</span>) },
          { key: 'open', label: '', render: (b) => (
            <Button variant="link" size="sm" onClick={() => onOpen(b.id)} aria-label={t('workspace.evidence.openFor', { name: documentName(b), defaultValue: `Review ${documentName(b)}` })}>
              {t('workspace.evidence.open', 'Review')}
            </Button>
          ) },
        ]} />
        {total > PAGE && (
          <div className="flex flex-wrap items-center justify-between gap-2 pt-3 text-caption text-fg-secondary">
            <span>{t('workspace.evidence.showing', { from: offset + 1, to: Math.min(offset + rows.length, total), total, defaultValue: `Showing ${offset + 1}–${Math.min(offset + rows.length, total)} of ${total}` })}</span>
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
