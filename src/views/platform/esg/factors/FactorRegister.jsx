'use client';

// The factor register: the state of the Bangladesh grid factor, and every factor version with its value, source and state.
import { useTranslation } from 'react-i18next';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { formatDates, formatMoment } from '../../../../lib/format';
import { Button, StatusBadge, Table, personName } from '../ui';
import { approvalAction, familyName } from './factorGovernance';

/** "from 1 Jan 2024", or both days when the factor has an end. */
export function useValidity() {
  const { t, i18n } = useTranslation();
  return (f) => (f.valid_to ? formatDates(f.valid_from, f.valid_to, i18n.language) : t('workspace.factorPage.fromDay', { day: formatDates(f.valid_from, null, i18n.language) }));
}

/** Where the Bangladesh grid-average electricity factor stands. Never shows an unapproved value as usable. */
export function GridFactorStatus({ status }) {
  const { t } = useTranslation();
  const F = (key) => t(`workspace.factors.${key}`);
  const validity = useValidity();
  const approved = status.state === 'approved';
  const text = {
    missing: F('gridMissing'), 'awaiting-approval': F('gridAwaiting'), 'evidence-missing': t('workspace.exception.FACTOR_EVIDENCE_MISSING'),
    approved: approved && `${Number(status.factor.kgco2e_per_unit)} kgCO₂e/${status.factor.unit}. ${status.factor.source_publisher}, ${status.factor.source_document} (${status.factor.source_year}), ${validity(status.factor)}.`,
  }[status.state];
  return (
    <section aria-label={F('gridTitle')} data-grid-factor={status.state} className={`border-l-2 pl-4 ${approved ? 'border-status-success' : 'border-status-warning'}`}>
      <h2 className="flex flex-wrap items-center gap-x-4 gap-y-1 font-sans text-base font-semibold tracking-normal text-fg-primary">{F('gridTitle')}
        <StatusChip tone={approved ? 'success' : 'waiting'}>{approved ? F('gridApproved') : t('workspace.factorPage.gridNotReady')}</StatusChip></h2>
      <p className="mt-1 max-w-prose text-ui text-fg-secondary">{text}{status.syntheticOnly ? ` ${F('gridSynthetic')}` : ''}{['missing', 'awaiting-approval'].includes(status.state) ? ` ${F('gridOwnSource')}` : ''}</p>
    </section>
  );
}

const APPROVAL_TEXT = { awaiting: 'awaiting', 'own-draft': 'ownDraft', 'blocked-synthetic': 'blockedSynthetic' };

export function FactorTable({ factors, caption, canAdmin, me, busy, onApprove, onOpen, readOnly = false }) {
  const { t, i18n } = useTranslation();
  const F = (key, options) => t(`workspace.factors.${key}`, options);
  const validity = useValidity();
  return (
    <Table caption={caption} rows={factors} columns={[
      { key: 'family', label: F('factor'), render: (f) => (
        <div className="sm:min-w-40">
          <Button variant="link" className="text-left" onClick={() => onOpen(f)} aria-label={F('detailsFor', { family: familyName(f), version: f.version })}>{familyName(f)} v{f.version}</Button>
          <span className="block text-caption text-fg-secondary">{t(`workspace.activity.${f.activity_type}`, f.activity_type)}, {f.factor_kind ? F(`form.kinds.${f.factor_kind}`) : 'Scope 1'}</span>
        </div>) },
      { key: 'kgco2e_per_unit', label: `${F('value')} (kgCO₂e)`, align: 'right', render: (f) => <span className="whitespace-nowrap tabular-nums"><span className="font-semibold">{Number(f.kgco2e_per_unit)}</span> /{f.unit}</span> },
      { key: 'uncertainty_pct', label: F('uncertainty'), align: 'right', render: (f) => <span className="whitespace-nowrap tabular-nums">{f.uncertainty_pct != null ? `±${Number(f.uncertainty_pct)}%` : F('uncertaintyUnknown')}</span> },
      { key: 'valid_from', label: F('effective'), render: (f) => <><span className="whitespace-nowrap">{validity(f)}</span><span className="block text-caption text-fg-secondary">{f.region}</span></> },
      { key: 'source_publisher', label: F('source'), render: (f) => (
        <div className="max-w-[24rem]">
          <span className="line-clamp-2">{f.source_publisher}{/[.!?]$/.test(f.source_publisher) ? '' : ','} {f.source_document} ({f.source_year})</span>
          <span className="block text-caption text-fg-secondary">{f.provenance_class && f.provenance_class !== 'PUBLISHED' ? <strong className="font-semibold text-status-warning">{F(f.provenance_class)}. </strong> : null}
            {[f.source_page_number && `p. ${f.source_page_number}`, f.source_file_sha256 ? `SHA-256 ${f.source_file_sha256.slice(0, 8)}…` : F('noFile')].filter(Boolean).join(', ')}</span>
        </div>) },
      { key: 'status', label: F('status'), render: (f) => (
        <>
          <StatusBadge status={f.status} />
          {f.status === 'APPROVED' && f.approved_by && <span className="block text-caption text-fg-secondary">{personName(f.approved_by, t)}{f.approved_at ? `, ${formatMoment(f.approved_at, i18n.language, 'day')}` : ''}</span>}
          {f.retire_requested_by && f.status !== 'RETIRED' && <span className="block text-caption text-fg-primary">{F('waitingRetire', { reason: f.retire_reason })}</span>}
        </>) },
      ...(readOnly ? [] : [{ key: 'actions', label: t('workspace.ledgerPage.actions'), hideLabel: true, align: 'right', render: (f) => {
        const next = approvalAction(f, { canAdmin, me });
        if (next === 'approve') return <Button size="sm" onClick={() => onApprove(f.id)} disabled={busy} aria-label={`${F('approve')}: ${familyName(f)} v${f.version}`}>{F('approve')}</Button>;
        return APPROVAL_TEXT[next] ? <span className="text-caption text-fg-secondary">{F(APPROVAL_TEXT[next])}</span> : null;
      } }]),
    ]} />
  );
}
