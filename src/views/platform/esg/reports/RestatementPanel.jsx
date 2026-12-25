'use client';

// Reopening a locked period (one person asks, another decides) and the comparison of two locked revisions.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, personName, useAction, useEsgData } from '../ui';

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
  const [rejectingReqId, setRejectingReqId] = useState(null);
  const [rejectComment, setRejectComment] = useState('');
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

  const requestRestatement = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    const created = await action.run(
      () => esgSend('POST', `/api/esg/periods/${periodId}/restatement-requests`, {
        reason: f.get('reason'),
        trigger_category: f.get('trigger_category') || 'ERROR_CORRECTION',
      }),
      S('requested'),
    );
    if (created) {
      form.reset();
      restatementReqs.reload();
    }
  };

  const approveRestatement = async (reqId) => {
    if (await action.run(
      () => esgSend('POST', `/api/esg/restatement-requests/${reqId}/approve`, {}),
      S('approved'),
    )) {
      restatementReqs.reload();
      onReopened();
    }
  };

  const rejectRestatement = async (reqId) => {
    if (!rejectComment.trim()) return;
    if (await action.run(
      () => esgSend('POST', `/api/esg/restatement-requests/${reqId}/reject`, { comment: rejectComment.trim() }),
      S('rejected'),
    )) {
      setRejectingReqId(null);
      setRejectComment('');
      restatementReqs.reload();
    }
  };

  return (
    <>
      <Notice error={action.error} message={action.message} />
      {(locked || reqList.length > 0) && (
      <Panel title={S('title')} description={S('description')}>
        {can.admin && locked && !hasPendingRestateReq && (
          <form onSubmit={requestRestatement} className="grid gap-3 sm:grid-cols-[260px_1fr_auto] sm:items-end" aria-label={S('title')}>
            <Select label={S('trigger')} name="trigger_category" options={TRIGGERS.map((id) => [id, S(id)])} required />
            <Input label={S('reason')} name="reason" required maxLength={2000} placeholder={S('reasonHint')} />
            <Button type="submit" variant="secondary" disabled={action.busy}>{S('request')}</Button>
          </form>
        )}
        {hasPendingRestateReq && locked && <p className="text-sm text-fg-primary">{S('waiting', { revision: period.revision })}</p>}

        <Loading state={restatementReqs} empty={S('none')}>
          <Table
            caption={S('title')}
            rows={reqList}
            columns={[
              {
                key: 'from_revision',
                label: S('revisions'),
                render: (r) => <span className="font-mono text-xs">{r.from_revision} → {r.to_revision ? r.to_revision : S('pending')}</span>,
              },
              { key: 'trigger_category', label: S('trigger'), render: (r) => S(r.trigger_category) },
              {
                key: 'reason',
                label: S('reason'),
                render: (r) => (
                  <div>
                    <div>{r.reason}</div>
                    {r.prior_snapshot_sha256 && (
                      <div className="font-mono text-[11px] text-fg-muted">{S('prior')} SHA-256: {r.prior_snapshot_sha256.slice(0, 16)}…</div>
                    )}
                    {r.review_comment && (
                      <div className="text-xs text-fg-secondary">{S('note')}: {r.review_comment}</div>
                    )}
                  </div>
                ),
              },
              {
                key: 'status',
                label: t('workspace.common.status'),
                render: (r) => (
                  <div className="space-y-1">
                    <StatusBadge status={r.status === 'PENDING' ? 'SUBMITTED' : r.status} />
                    <div className="text-[11px] text-fg-muted">{S('requestedBy')}: {personName(r.requested_by, t)}</div>
                    {r.reviewed_by && <div className="text-[11px] text-fg-muted">{t('workspace.ledgerPage.approvedBy')}: {personName(r.reviewed_by, t)}</div>}
                  </div>
                ),
              },
              {
                key: 'workflow',
                label: S('decision'),
                render: (r) => {
                  if (r.status !== 'PENDING' || !can.review) return <span className="text-xs text-fg-muted">—</span>;
                  const isSelf = r.requested_by === me;
                  return (
                    <div className="space-y-2">
                      <div className="flex flex-wrap gap-2">
                        <Button size="sm" disabled={action.busy || isSelf} onClick={() => approveRestatement(r.id)}>
                          {S('approve')}
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          disabled={action.busy || isSelf}
                          onClick={() => setRejectingReqId(rejectingReqId === r.id ? null : r.id)}
                        >
                          {t('workspace.ledgerPage.reject')}
                        </Button>
                      </div>
                      {isSelf && <div className="text-[11px] text-fg-secondary">{S('other')}</div>}
                      {rejectingReqId === r.id && !isSelf && (
                        <div className="flex flex-col gap-2 pt-1">
                          <Input
                            label={S('rejectReason')}
                            value={rejectComment}
                            onChange={(e) => setRejectComment(e.target.value)}
                          />
                          <Button size="sm" variant="secondary" disabled={action.busy || !rejectComment.trim()} onClick={() => rejectRestatement(r.id)}>
                            {t('workspace.ledgerPage.reject')}
                          </Button>
                        </div>
                      )}
                    </div>
                  );
                },
              },
            ]}
          />
        </Loading>
      </Panel>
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
                <p className="text-xs text-fg-secondary">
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
                    { key: 'from', label: String(revisionDiff.data.from_snapshot.revision), render: (r) => r.from ?? R('notReported') },
                    { key: 'to', label: String(revisionDiff.data.to_snapshot.revision), render: (r) => r.to ?? R('notReported') },
                    { key: 'delta', label: S('difference'), render: (r) => (r.delta != null ? <span className="font-mono text-xs font-semibold">{Number(r.delta) > 0 ? `+${r.delta}` : r.delta}</span> : '—') },
                    { key: 'delta_pct', label: S('differencePct'), render: (r) => (r.delta_pct != null ? <span className="font-mono text-xs">{Number(r.delta_pct) > 0 ? `+${r.delta_pct}%` : `${r.delta_pct}%`}</span> : '—') },
                  ]}
                />
              </div>
            ) : (
              <p className="text-sm text-fg-secondary">{S('choose')}</p>
            )}
          </Loading>
        </Panel>
      )}
    </>
  );
}
