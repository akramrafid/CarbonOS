'use client';

// Presentational pieces of the factor workspace: the Bangladesh grid-factor status and the factor register table.
import { useTranslation } from 'react-i18next';
import { Button, StatusBadge, Table } from '../ui';
import { approvalAction, effectivePeriod, familyName } from './factorGovernance';

/** Where the Bangladesh grid-average electricity factor stands. Never shows an unapproved value as usable. */
export function GridFactorStatus({ status }) {
  const { t } = useTranslation();
  const tone = status.state === 'approved' ? 'border-accent/40 bg-accent/10' : 'border-status-warning/40 bg-status-warning/10';
  return (
    <section aria-label={t('workspace.factors.gridTitle', 'Bangladesh grid-average electricity factor')} className={`rounded-2xl border p-4 sm:p-5 ${tone}`} data-grid-factor={status.state}>
      <h3 className="text-sm font-bold text-fg-primary">{t('workspace.factors.gridTitle', 'Bangladesh grid-average electricity factor')}</h3>
      {status.state === 'evidence-missing' ? <p className="mt-1 text-sm text-fg-primary">{t('workspace.exception.FACTOR_EVIDENCE_MISSING')}</p> : status.state === 'approved' ? (
        <p className="mt-1 text-sm text-fg-primary">
          {t('workspace.factors.gridApproved', 'Approved')}: <span className="font-mono">{Number(status.factor.kgco2e_per_unit)} kgCO₂e/{status.factor.unit}</span>
          {' · '}{status.factor.source_publisher}, {status.factor.source_document} ({status.factor.source_year}) · {effectivePeriod(status.factor)}
        </p>
      ) : (
        <div className="mt-1 space-y-2 text-sm text-fg-primary">
          <p>
            {status.state === 'missing'
              ? t('workspace.factors.gridMissing', 'No factor yet. Location-based Scope 2 for Bangladesh facilities reports MISSING_FACTOR until one is approved.')
              : t('workspace.factors.gridAwaiting', 'A proposal exists but is not approved, so it is not used in any calculation. Location-based Scope 2 for Bangladesh facilities reports MISSING_FACTOR until a factor is approved.')}
          </p>
          {status.state === 'awaiting-approval' && status.syntheticOnly && (
            <p className="text-xs text-fg-secondary">
              {t('workspace.factors.gridSynthetic', 'The proposal is derived from unverified inputs. It cannot be approved until the official source documents (national generation and fuel statistics, and import factors) are supplied and checked by a second person.')}
            </p>
          )}
          <p className="text-xs text-fg-secondary">
            {t('workspace.factors.gridOwnSource', 'An administrator can add a factor from a published source the organisation holds; it still needs a second administrator’s approval.')}
          </p>
        </div>
      )}
    </section>
  );
}

const APPROVAL_TEXT = {
  awaiting: ['workspace.factors.awaiting', 'Awaiting a second administrator'],
  'own-draft': ['workspace.factors.ownDraft', 'You created this draft; another administrator must approve it'],
  'blocked-synthetic': ['workspace.factors.blockedSynthetic', 'Derived from unverified inputs; cannot be approved'],
};

export function FactorTable({ factors, caption, canAdmin, me, busy, onApprove, onOpen, readOnly = false }) {
  const { t } = useTranslation();
  return (
    <Table caption={caption} rows={factors} columns={[
      { key: 'family', label: t('workspace.factors.factor', 'Factor'), render: (f) => <span className="font-mono text-xs">{familyName(f)} v{f.version}</span> },
      { key: 'activity_type', label: t('workspace.factors.activity', 'Activity'), render: (f) => <>{t(`workspace.activity.${f.activity_type}`, f.activity_type)}<span className="block text-xs text-fg-secondary">{f.factor_kind ? t(`workspace.factors.form.kinds.${f.factor_kind}`, f.factor_kind) : 'Scope 1'}</span></> },
      { key: 'kgco2e_per_unit', label: t('workspace.factors.value', 'Value'), render: (f) => <span className="font-mono tabular-nums">{Number(f.kgco2e_per_unit)} kgCO₂e/{f.unit}</span> },
      { key: 'region', label: t('workspace.factors.region', 'Region') },
      { key: 'valid_from', label: t('workspace.factors.effective', 'Effective'), render: (f) => <span className="font-mono text-xs">{effectivePeriod(f)}</span> },
      { key: 'source_publisher', label: t('workspace.factors.source', 'Source'), render: (f) => (
        <span className="text-xs">
          {f.source_publisher} — {f.source_document} ({f.source_year}){f.source_table_ref ? `, ${f.source_table_ref}` : ''}{f.source_page_number ? `, p. ${f.source_page_number}` : ''}
          {f.source_file_sha256 && <span className="block font-mono text-[10px] text-fg-muted">SHA-256 {f.source_file_sha256.slice(0, 12)}…</span>}
          {f.is_custom && <span className="ml-1 rounded border border-status-warning/40 px-1 font-mono text-[10px] text-status-warning">CUSTOM</span>}
          {f.provenance_class && f.provenance_class !== 'PUBLISHED' && (
            <span className="ml-1 rounded border border-status-danger/40 px-1 font-mono text-[10px] text-status-danger">{f.provenance_class}</span>
          )}
        </span>
      ) },
      { key: 'gwp_basis', label: 'GWP' },
      { key: 'uncertainty_pct', label: t('workspace.factors.uncertainty', 'Uncertainty (95%)'), render: (f) => (f.uncertainty_pct != null ? `±${Number(f.uncertainty_pct)}%` : t('workspace.factors.uncertaintyUnknown')) },
      { key: 'status', label: t('workspace.factors.status', 'Status'), render: (f) => (
        <span className="text-xs">
          <StatusBadge status={f.status} />
          {f.status === 'APPROVED' && f.approved_by && (
            <span className="block text-fg-secondary">{t('workspace.factors.approvedBy', 'by')} {f.approved_by}{f.approved_at ? ` · ${String(f.approved_at).slice(0, 10)}` : ''}</span>
          )}
          {f.retire_requested_by && f.status !== 'RETIRED' && <span className="block text-fg-primary">{t('workspace.factors.waitingRetire', { reason: f.retire_reason })}</span>}
        </span>
      ) },
      { key: 'actions', label: t('workspace.ledgerPage.actions'), render: (f) => {
        const action = readOnly ? 'none' : approvalAction(f, { canAdmin, me });
        const text = APPROVAL_TEXT[action];
        return (
          <div className="flex flex-col items-start gap-2">
            <Button size="sm" variant="secondary" onClick={() => onOpen(f)} aria-label={t('workspace.factors.detailsFor', { family: familyName(f), version: f.version })}>{t('workspace.factors.details')}</Button>
            {action === 'approve' && <Button size="sm" variant="secondary" onClick={() => onApprove(f.id)} disabled={busy}>{t('workspace.factors.approve', 'Approve')}</Button>}
            {text && <span className="text-xs text-fg-secondary">{t(text[0], text[1])}</span>}
          </div>
        );
      } },
    ]} />
  );
}
