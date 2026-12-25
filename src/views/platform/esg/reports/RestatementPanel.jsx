'use client';

// Reopening a locked period (one person asks, another decides) and the comparison of two locked revisions.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../../components/ui/Dialog';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, formValues, personName, useAction, useEsgData } from '../ui';

const TRIGGERS = ['ERROR_CORRECTION', 'STRUCTURAL_CHANGE', 'METHODOLOGY_UPDATE', 'AUDITOR_FINDING'];

// Rows of the server's revision comparison, in display order.
const DELTAS = [
  ['scope1_tco2e', 'reports.scope1', 'tCO₂e'], ['scope2_location_tco2e', 'reports.scope2Location', 'tCO₂e'],
  ['scope2_market_tco2e', 'reports.scope2Market', 'tCO₂e'], ['scope3_tco2e', 'reports.scope3', 'tCO₂e'],
  ['total_scope1_2_location_tco2e', 'restate.scope12', 'tCO₂e'], ['energy_total_mwh', 'restate.energy', 'MWh'],
];

export default function RestatementPanel({ periodId, period, snapshots: snapshotList, can, me, onReopened }) {
  const { t } = useTranslation();
  const R = (key, options) => t(`workspace.reports.${key}`, options);
  const S = (key, options) => t(`workspace.restate.${key}`, options);
  const [asking, setAsking] = useState(false);
  const [refusing, setRefusing] = useState(null); // id of the request that is refused
  const [cmpFromRev, setCmpFromRev] = useState('');
  const [cmpToRev, setCmpToRev] = useState('');
  const restatementReqs = useEsgData(periodId ? `/api/esg/periods/${periodId}/restatement-requests?limit=50` : null);

  const cmpQuery = periodId
    ? `/api/esg/periods/${periodId}/revisions/compare${
        cmpFromRev && cmpToRev ? `?from_revision=${encodeURIComponent(cmpFromRev)}&to_revision=${encodeURIComponent(cmpToRev)}` : ''
      }`
    : null;
  const revisionDiff = useEsgData(cmpQuery);
  const { reload: compareAgain } = revisionDiff;
  useEffect(() => { compareAgain(); }, [snapshotList.length, compareAgain]); // a period was locked again
  const action = useAction();
  const reqList = restatementReqs.data?.items || [];
  const locked = period?.status === 'LOCKED';
  const hasPendingRestateReq = reqList.some((r) => r.status === 'PENDING' && r.from_revision === period?.revision);

  const send = async (path, body, message, after) => {
    if (!(await action.run(() => esgSend('POST', path, body), S(message)))) return;
    setAsking(false); setRefusing(null);
    restatementReqs.reload();
    after?.();
  };
  const ask = (e) => {
    e.preventDefault();
    send(`/api/esg/periods/${periodId}/restatement-requests`, formValues(e.currentTarget), 'requested');
  };
  const refuse = (e) => {
    e.preventDefault();
    send(`/api/esg/restatement-requests/${refusing}/reject`, formValues(e.currentTarget), 'rejected');
  };
  const decision = (r) => {
    if (r.status !== 'PENDING' || !can.review) return null;
    if (r.requested_by === me) return <span className="text-caption text-fg-secondary">{S('other')}</span>;
    return (
      <div className="flex flex-wrap gap-2 sm:justify-end">
        <Button size="sm" disabled={action.busy} onClick={() => send(`/api/esg/restatement-requests/${r.id}/approve`, {}, 'approved', onReopened)}>{S('approve')}</Button>
        <Button size="sm" variant="ghost" disabled={action.busy} onClick={() => setRefusing(r.id)}>{t('workspace.ledgerPage.reject')}</Button>
      </div>
    );
  };

  return (
    <>
      {!asking && !refusing && (action.error || action.message) && <Notice error={action.error} message={action.message} />}
      {(locked || reqList.length > 0) && (
      <Panel title={S('title')} description={S('description')} actions={can.admin && locked && !hasPendingRestateReq && <Button onClick={() => setAsking(true)}>{S('request')}</Button>}>
        {hasPendingRestateReq && locked && <p className="text-ui text-fg-primary">{S('waiting', { revision: period.revision })}</p>}
        <Loading state={restatementReqs} empty={S('none')}>
          <Table caption={S('title')} rows={reqList} columns={[
            { key: 'from_revision', label: S('revisions'), render: (r) => <span className="whitespace-nowrap tabular-nums">{r.from_revision} → {r.to_revision || S('pending')}</span> },
            { key: 'trigger_category', label: S('trigger'), render: (r) => S(r.trigger_category) },
            { key: 'reason', label: S('reason'), render: (r) => (
              <div className="max-w-md">{r.reason}
                {r.prior_snapshot_sha256 && <span className="block text-caption text-fg-secondary">{S('prior')}: <span className="font-mono">SHA-256 {r.prior_snapshot_sha256.slice(0, 16)}…</span></span>}
                {r.review_comment && <span className="block text-caption text-fg-secondary">{S('note')}: {r.review_comment}</span>}
              </div>) },
            { key: 'status', label: t('workspace.common.status'), render: (r) => (
              <><StatusBadge status={r.status === 'PENDING' ? 'SUBMITTED' : r.status} />
                <span className="block text-caption text-fg-secondary">{S('requestedBy')}: {personName(r.requested_by, t)}{r.reviewed_by ? ` · ${t('workspace.ledgerPage.approvedBy')}: ${personName(r.reviewed_by, t)}` : ''}</span></>) },
            { key: 'workflow', label: S('decision'), hideLabel: true, align: 'right', render: decision },
          ]} />
        </Loading>
      </Panel>
      )}
      {asking && (
        <Dialog side="right" onClose={() => setAsking(false)} title={S('request')} subtitle={S('description')}>
          <form onSubmit={ask} className="space-y-4" aria-label={S('title')}>
            <Select label={S('trigger')} name="trigger_category" options={TRIGGERS.map((id) => [id, S(id)])} required />
            <Input label={S('reason')} hint={S('reasonHint')} name="reason" required maxLength={2000} />
            <Notice error={action.error} />
            <Button type="submit" disabled={action.busy}>{S('request')}</Button>
          </form>
        </Dialog>
      )}
      {refusing && (
        <Dialog onClose={() => setRefusing(null)} title={t('workspace.ledgerPage.reject')} subtitle={S('rejected')}>
          <form onSubmit={refuse} className="space-y-4">
            <Input label={S('rejectReason')} name="comment" required maxLength={2000} />
            <Notice error={action.error} />
            <Button type="submit" variant="destructive" disabled={action.busy}>{t('workspace.ledgerPage.reject')}</Button>
          </form>
        </Dialog>
      )}

      {snapshotList.length >= 2 && (
        <Panel
          title={S('compareTitle')}
          description={S('compareDescription')}
          actions={
            <div className="flex flex-wrap items-end gap-3">
              <div className="w-36">
                <Select
                  label={S('from')}
                  value={cmpFromRev || String(snapshotList[snapshotList.length - 2]?.revision || '')}
                  onChange={(e) => setCmpFromRev(e.target.value)}
                  options={snapshotList.map((s) => [String(s.revision), String(s.revision)])}
                />
              </div>
              <div className="w-36">
                <Select
                  label={S('to')}
                  value={cmpToRev || String(snapshotList[snapshotList.length - 1]?.revision || '')}
                  onChange={(e) => setCmpToRev(e.target.value)}
                  options={snapshotList.map((s) => [String(s.revision), String(s.revision)])}
                />
              </div>
            </div>
          }
        >
          <Loading state={revisionDiff} empty={S('choose')}>
            {revisionDiff.data?.comparable ? (
              <div className="space-y-3">
                <p className="text-caption text-fg-secondary">
                  {revisionDiff.data.from_snapshot.revision} ({revisionDiff.data.from_snapshot.content_sha256.slice(0, 12)}…) → {revisionDiff.data.to_snapshot.revision} ({revisionDiff.data.to_snapshot.content_sha256.slice(0, 12)}…)
                </p>
                <Table
                  caption={S('compareTitle')}
                  rowKey="metric"
                  rows={DELTAS.map(([key, label, unit]) => ({
                    metric: `${t(`workspace.${label}`)}${unit === 'MWh' ? '' : ` (${unit})`}`,
                    ...(revisionDiff.data.deltas?.[key] || {}),
                  }))}
                  columns={[
                    { key: 'metric', label: S('measure') },
                    { key: 'from', align: 'right', label: String(revisionDiff.data.from_snapshot.revision), render: (r) => r.from ?? R('notReported') },
                    { key: 'to', align: 'right', label: String(revisionDiff.data.to_snapshot.revision), render: (r) => r.to ?? R('notReported') },
                    { key: 'delta', align: 'right', label: S('difference'), render: (r) => (r.delta != null ? <span className="font-semibold tabular-nums">{Number(r.delta) > 0 ? `+${r.delta}` : r.delta}</span> : '—') },
                    { key: 'delta_pct', align: 'right', label: S('differencePct'), render: (r) => (r.delta_pct != null ? <span className="tabular-nums">{Number(r.delta_pct) > 0 ? `+${r.delta_pct}%` : `${r.delta_pct}%`}</span> : '—') },
                  ]}
                />
              </div>
            ) : (
              <p className="text-ui text-fg-secondary">{S('choose')}</p>
            )}
          </Loading>
        </Panel>
      )}
    </>
  );
}
