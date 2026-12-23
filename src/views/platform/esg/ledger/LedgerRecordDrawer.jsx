'use client';

// One activity record: its facts, its evidence, the calculation engine's own lineage for it, and its audit history.
// Read-only: changing a record still happens through submit / review / correct in the ledger, under the API's rules.
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { StatusBadge, errorText, formatQuantity, personName, auditText, useEsgData } from '../ui';
import { billIdOf } from '../evidence/evidenceModel';
import { hasEvidenceMetadata } from '../../../../lib/ledgerEvidence';
import { sectionHref } from '../../../../config/workspaceSections';
import { latestRun, lineageForRecord } from '../calculationRuns';
import { formatDates, formatMoment } from '../../../../lib/format';

function useLatestRun(periodId) {
  const [state, setState] = useState({ loading: true, run: null, error: null });
  useEffect(() => {
    let live = true;
    latestRun(periodId).then(
      (run) => { if (live) setState({ loading: false, run, error: null }); },
      (err) => { if (live) setState({ loading: false, run: null, error: errorText(err) }); },
    );
    return () => { live = false; };
  }, [periodId]);
  return state;
}

function LineageBlock({ record, run }) {
  const { t } = useTranslation();
  if (run.loading) return <p role="status" className="text-ui text-fg-secondary">{t('workspace.ledger.loadingLineage', 'Loading calculation…')}</p>;
  if (run.error) return <p role="alert" className="text-ui text-status-danger">{run.error}</p>;
  const lineage = lineageForRecord(run.run, record.id);

  if (lineage.state === 'no-run') {
    return <p className="text-ui text-fg-secondary">{t('workspace.ledger.noRun', 'This period has not been calculated yet.')}</p>;
  }
  if (lineage.state === 'not-in-run') {
    return (
      <p className="text-ui text-fg-secondary">
        {record.status === 'APPROVED'
          ? t('workspace.ledger.approvedAfterRun', 'Approved after the latest calculation run. Run the calculation again to include it.')
          : t('workspace.ledger.onlyApproved', { status: t(`workspace.status.${record.status}`) })}
      </p>
    );
  }
  return (
    <div className="space-y-3">
      <p className="text-caption text-fg-secondary">
        {t('workspace.ledger.fromRun', 'From calculation run')} <span className="font-mono">{String(lineage.run.id).slice(0, 8)}</span>
        {lineage.run.methodology ? ` · ${lineage.run.methodology}` : ''}{lineage.run.gwpBasis ? ` · GWP ${lineage.run.gwpBasis}` : ''}
      </p>
      {lineage.lines.map((line, idx) => (
        <div key={`${line.factor_id}-${idx}`} className="space-y-3 border-l-2 border-accent pl-4">
          <p className="break-words font-mono text-caption text-fg-primary" data-lineage-formula>{line.formula}</p>
          <FactList>
            <Fact label={t('workspace.ledger.scope', 'Scope')}>{line.scope}</Fact>
            <Fact label={t('workspace.ledger.method', 'Method')}>{line.method}</Fact>
            <Fact label={t('workspace.ledger.factor', 'Emission factor')}>
              {line.factor_id ? (
                <Link href={sectionHref('factors')} className="font-mono text-accent underline-offset-4 hover:underline">
                  {String(line.factor_id).slice(0, 8)}{line.factor_version != null ? ` v${line.factor_version}` : ''}
                </Link>
              ) : (line.factor_ref || '—')}
            </Fact>
            <Fact label={t('workspace.ledger.share', 'Inclusion share')}>{line.inclusion_share}</Fact>
            <Fact label={t('workspace.ledger.emissions', 'Emissions')}>{line.emissions_kg} kgCO₂e</Fact>
            <Fact label={t('workspace.ledger.uncertainty', 'Uncertainty (95%)')}>{line.uncertainty_pct != null ? `±${Number(line.uncertainty_pct)}%` : t('workspace.unc.unknown')}</Fact>
          </FactList>
        </div>
      ))}
      {[...lineage.exceptions, ...lineage.excluded].map((x, idx) => (
        <p key={`${x.code || 'excluded'}-${idx}`} className="border-l-2 border-status-warning bg-status-warning/10 px-3 py-2 text-caption text-fg-primary">
          <span className="font-mono font-semibold">{x.code || t('workspace.ledger.excluded', 'EXCLUDED')}</span>{x.detail || x.reason ? ` — ${x.detail || x.reason}` : ''}
        </p>
      ))}
      <p className="text-caption text-fg-muted">{t('workspace.ledger.serverLineage', 'Shown exactly as the calculation engine recorded it; nothing is recalculated in the browser.')}</p>
    </div>
  );
}

function AuditBlock({ recordId, canReview }) {
  const { t, i18n } = useTranslation();
  const events = useEsgData(canReview ? `/api/esg/audit-events?entity_id=${recordId}&limit=50` : null);
  if (!canReview) return <p className="text-ui text-fg-secondary">{t('workspace.ledger.auditNeedsReview', 'Audit history is visible to roles with the review permission.')}</p>;
  if (events.loading) return <p role="status" className="text-ui text-fg-secondary">{t('workspace.ledger.loadingAudit', 'Loading history…')}</p>;
  if (events.error) return <p role="alert" className="text-ui text-status-danger">{events.error}</p>;
  const items = events.data?.items || [];
  if (!items.length) return <p className="text-ui text-fg-secondary">{t('workspace.ledger.noAudit', 'No recorded events for this record.')}</p>;
  return (
    <ol className="space-y-2">
      {items.map((e) => (
        <li key={e.id} className="text-caption">
          <span className="font-medium text-fg-primary">{auditText(e.action, t)}</span>
          <span className="text-fg-secondary"> · {personName(e.actor_sub, t)} · {formatMoment(e.created_at, i18n.language)}</span>
        </li>
      ))}
    </ol>
  );
}

export default function LedgerRecordDrawer({ record, facilityName, canReview, onClose }) {
  const { t, i18n } = useTranslation();
  const run = useLatestRun(record.period_id);
  const hasEvidence = hasEvidenceMetadata(record);
  return (
    <EvidenceDrawer
      onClose={onClose}
      title={`${t(`workspace.activity.${record.activity_type}`)}, ${facilityName || record.facility_id}`}
      subtitle={formatDates(record.activity_start, record.activity_end, i18n.language)}
    >
      <div className="space-y-5" data-ledger-record={record.id}>
        <FactList>
          <Fact label={t('workspace.ledger.status', 'Status')}><StatusBadge status={record.status} /></Fact>
          <Fact label={t('workspace.ledger.quantity', 'Quantity')}>
            <span className="tabular-nums">{formatQuantity(record.quantity)} {record.unit}</span>
            {record.unit_raw && record.unit_raw !== record.unit && (
              <span className="block text-caption text-fg-secondary">{t('workspace.ledger.entered', 'entered')} {formatQuantity(record.quantity_raw)} {record.unit_raw}</span>
            )}
          </Fact>
          <Fact label={t('workspace.ledger.meter', 'Meter / account')}>{record.meter_ref}</Fact>
          <Fact label={t('workspace.ledger.dataQuality', 'Data quality')}>{record.data_quality ? t(`workspace.ledgerPage.${record.data_quality}`, record.data_quality) : null}</Fact>
          <Fact label={t('workspace.ledgerPage.enteredBy')}>{personName(record.created_by, t)}</Fact>
          <Fact label={t('workspace.ledgerPage.approvedBy')}>{record.reviewed_by ? `${personName(record.reviewed_by, t)}, ${formatMoment(record.reviewed_at, i18n.language)}` : null}</Fact>
          {record.review_comment && <Fact label={t('workspace.ledger.reviewComment', 'Review comment')}>{record.review_comment}</Fact>}
          {record.supersedes_id && <Fact label={t('workspace.ledger.supersedes', 'Corrects record')}><span className="font-mono">{String(record.supersedes_id).slice(0, 8)}</span></Fact>}
        </FactList>

        <EvidenceSection title={t('workspace.ledger.evidence', 'Evidence')}>
          {hasEvidence ? (
            <FactList>
              <Fact label={t('workspace.ledger.sourceType', 'Source type')}>{t(`workspace.ledgerPage.${billIdOf(record) ? 'bill' : record.source_type}`, record.source_type)}</Fact>
              <Fact label={t('workspace.ledger.sourceRef', 'Reference')}>
                {billIdOf(record)
                  ? <Link href={sectionHref('evidence', { bill: billIdOf(record) })} className="font-medium text-accent underline underline-offset-4">{t('workspace.ledgerPage.openBill')}</Link>
                  : record.source_ref}
              </Fact>
              {record.source_document_id && (
                <Fact label={t('workspace.ledger.document', 'Document')}>
                  <Link href={sectionHref('evidence')} className="font-mono text-accent underline-offset-4 hover:underline">{String(record.source_document_id).slice(0, 8)}</Link>
                </Fact>
              )}
              {record.evidence_snippet && (
                <Fact wide label={t('workspace.ledger.excerpt', 'Excerpt')}><q>{record.evidence_snippet}</q></Fact>
              )}
            </FactList>
          ) : (
            <p className="text-ui text-fg-secondary">{t('workspace.ledger.noEvidence', 'No reference to a source document, page or excerpt was recorded.')}</p>
          )}
          <p className="text-caption text-fg-muted">{t('workspace.ledger.evidenceNote', 'A reference shows where the value came from; it does not prove the value is correct.')}</p>
        </EvidenceSection>

        <EvidenceSection title={t('workspace.ledger.calculation', 'Calculation lineage')}>
          <LineageBlock record={record} run={run} />
        </EvidenceSection>

        <EvidenceSection title={t('workspace.ledger.audit', 'Audit history')}>
          <AuditBlock recordId={record.id} canReview={canReview} />
        </EvidenceSection>
      </div>
    </EvidenceDrawer>
  );
}
