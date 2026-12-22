// Calculation explorer, data-quality exceptions, period lock, dual-control restatement, and snapshot diff.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgDownload, esgGet, esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, errorText, formatQuantity, formatTonnes, keepInAddress, personName, useAction, useEsgData } from './ui';
import ReportDocument, { runAsReport } from './reports/ReportDocument';

const TRIGGERS = ['ERROR_CORRECTION', 'STRUCTURAL_CHANGE', 'METHODOLOGY_UPDATE', 'AUDITOR_FINDING'];

// Rows of the server's revision comparison, in display order.
const DELTAS = [
  ['scope1_tco2e', 'reports.scope1', 'tCO₂e'], ['scope2_location_tco2e', 'reports.scope2Location', 'tCO₂e'],
  ['scope2_market_tco2e', 'reports.scope2Market', 'tCO₂e'], ['scope3_tco2e', 'reports.scope3', 'tCO₂e'],
  ['total_scope1_2_location_tco2e', 'restate.scope12', 'tCO₂e'], ['energy_total_mwh', 'restate.energy', 'MWh'],
];

function Total({ id, label, kg, note, unc }) {
  const { t } = useTranslation();
  return (
    <div className="rounded-xl border border-border-subtle bg-bg-canvas p-4" data-run-total={id}>
      <div className="text-sm text-fg-secondary">{label}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums text-fg-primary">{kg == null ? t('workspace.reports.notReported') : formatTonnes(kg)}</div>
      {unc?.uncertainty_pct != null && (
        <div className="mt-1 text-xs text-fg-secondary">{t('workspace.reports.uncertainty', { pct: unc.uncertainty_pct })}{unc.coverage_pct != null && Number(unc.coverage_pct) < 100 ? `, ${t('workspace.reports.covers', { pct: unc.coverage_pct })}` : ''}</div>
      )}
      {note && <div className="mt-1 text-xs text-fg-secondary">{note}</div>}
    </div>
  );
}

/** The same note on many records is one row with a count; each record keeps its own note in its ledger details. */
export function groupExceptions(exceptions = []) {
  const groups = new Map();
  exceptions.forEach((x) => {
    const key = `${x.code}|${x.blocking}|${x.activity_type}`;
    const g = groups.get(key) || { ...x, key, count: 0, facilities: new Set() };
    g.count += 1;
    if (x.facility_id) g.facilities.add(x.facility_id);
    groups.set(key, g);
  });
  return [...groups.values()].sort((a, b) => Number(b.blocking) - Number(a.blocking));
}

export default function ReportsPanel({ org, can, me, periods, facilities, initialPeriod, onPeriodsChanged }) {
  const { t } = useTranslation();
  const R = (key, options) => t(`workspace.reports.${key}`, options);
  const S = (key, options) => t(`workspace.restate.${key}`, options);
  // The period in the link, else the one being worked on.
  const [periodId, setPeriodId] = useState((periods?.find((p) => p.id === initialPeriod) || periods?.find((p) => p.status === 'OPEN') || periods?.[0])?.id || '');
  const [report, setReport] = useState(null); // {data, sha256}: the report that is open for reading
  const [run, setRun] = useState(undefined); // undefined: still loading, null: none yet, false: could not be read
  const [runError, setRunError] = useState(null);
  const [rejectingReqId, setRejectingReqId] = useState(null);
  const [rejectComment, setRejectComment] = useState('');
  const [cmpFromRev, setCmpFromRev] = useState('');
  const [cmpToRev, setCmpToRev] = useState('');

  const snapshots = useEsgData(periodId ? `/api/esg/periods/${periodId}/snapshots` : null);
  const restatementReqs = useEsgData(periodId ? `/api/esg/periods/${periodId}/restatement-requests?limit=50` : null);
  const scope3Records = useEsgData(periodId ? `/api/esg/scope3-records?period_id=${encodeURIComponent(periodId)}&limit=200` : null);

  const cmpQuery = periodId
    ? `/api/esg/periods/${periodId}/revisions/compare${
        cmpFromRev && cmpToRev ? `?from_revision=${encodeURIComponent(cmpFromRev)}&to_revision=${encodeURIComponent(cmpToRev)}` : ''
      }`
    : null;
  const revisionDiff = useEsgData(cmpQuery);

  const action = useAction();
  const period = (periods || []).find((p) => p.id === periodId);
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));

  // Show the latest run for the period so a second person can review and approve it.
  useEffect(() => {
    if (!periodId) return;
    let live = true;
    esgGet(`/api/esg/periods/${periodId}/calculations?limit=1`)
      .then((list) => (list.items[0] ? esgGet(`/api/esg/calculations/${list.items[0].id}`) : null))
      .then((latest) => live && setRun(latest), (e) => { if (live) { setRun(false); setRunError(errorText(e)); } });
    return () => { live = false; };
  }, [periodId, period?.status, period?.revision]);

  if (!periods?.length) return <Panel title={R('title')}><p className="text-sm text-fg-secondary">{R('setupFirst')}</p></Panel>;

  const snapshotList = Array.isArray(snapshots.data) ? snapshots.data : snapshots.data?.items || [];
  const reqList = restatementReqs.data?.items || [];
  const approvedScope3 = (scope3Records.data?.items || []).filter((r) => r.status === 'APPROVED');
  const approvedScope3Kg = approvedScope3.reduce((sum, r) => sum + Number(r.emissions_kg || 0), 0);

  const calculate = async () => {
    const created = await action.run(() => esgSend('POST', `/api/esg/periods/${periodId}/calculate`), R('done'));
    if (created) {
      setReport(null);
      setRun((await action.run(() => esgGet(`/api/esg/calculations/${created.id}`), R('done'))) ?? null);
    }
  };

  const lock = async () => {
    if (await action.run(() => esgSend('POST', `/api/esg/periods/${periodId}/lock`, { calculation_run_id: run.id }),
      R('lockedDone'))) {
      setRun(null);
      snapshots.reload();
      revisionDiff.reload();
      onPeriodsChanged();
    }
  };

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
      () => esgSend('POST', `/api/esg/restatement-requests/${reqId}/approve`, { comment: 'Approved under dual control' }),
      S('approved'),
    )) {
      restatementReqs.reload();
      snapshots.reload();
      revisionDiff.reload();
      onPeriodsChanged();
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

  const download = async (snap, format) => {
    const file = await action.run(() => esgDownload(`/api/esg/snapshots/${snap.id}/export?format=${format}`));
    if (!file) return;
    const url = URL.createObjectURL(new Blob([file.text], { type: format === 'csv' ? 'text/csv' : 'application/json' }));
    const a = Object.assign(document.createElement('a'), { href: url, download: `esg-report-${period.name}-r${snap.revision}.${format}` });
    a.click();
    URL.revokeObjectURL(url);
  };

  const readSnapshot = async (snap) => {
    const file = await action.run(() => esgDownload(`/api/esg/snapshots/${snap.id}/export?format=json`));
    if (file) setReport({ data: JSON.parse(file.text), sha256: snap.content_sha256 });
  };

  const blocking = run?.exceptions?.filter((x) => x.blocking) || [];
  const hasPendingRestateReq = reqList.some((r) => r.status === 'PENDING' && r.from_revision === period?.revision);
  const locked = period?.status === 'LOCKED';
  const lineCount = (run?.lines || []).length;
  if (report) {
    return <ReportDocument report={report.data} sha256={report.sha256} canReview={can.review} onClose={() => setReport(null)} />;
  }
  return (
    <div className="space-y-6">
      <Notice error={action.error} message={action.message} />
      <Panel title={R('title')} description={R('description')}
        actions={<div className="flex flex-wrap items-end gap-3">
          <div className="w-full sm:w-72"><Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); keepInAddress('period', e.target.value); setRun(undefined); setCmpFromRev(''); setCmpToRev(''); }}
            options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} /></div>
          {can.write && period?.status === 'OPEN' && <Button variant="primary" onClick={calculate} disabled={action.busy}>{R(action.busy ? 'running' : 'run')}</Button>}
        </div>}>
        {locked && <p className="text-sm text-fg-secondary">{R('locked', { revision: period.revision })}</p>}
        {run === undefined && <p role="status" className="min-h-[60vh] text-sm text-fg-secondary">{t('workspace.common.loading')}</p>}
        {run === false && <Notice error={runError} />}
        {run === null && !action.busy && !locked && <p className="text-sm text-fg-secondary">{R('none')}</p>}
        {run && (
          <div className="space-y-4" data-calculation-run={run.id}>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Total id="scope1" label={R('scope1')} kg={run.scope1_kg} unc={run.uncertainty?.scope1} />
              <Total id="scope2-location" label={R('scope2Location')} kg={run.scope2_location_kg} unc={run.uncertainty?.scope2_location} />
              <Total id="scope2-market" label={R('scope2Market')} kg={run.scope2_market_kg} unc={run.uncertainty?.scope2_market}
                note={run.scope2_market_kg == null ? R('marketMissing') : (run.exceptions || []).some((x) => x.code === 'MARKET_FALLBACK_GRID_AVERAGE') ? R('marketFallback') : null} />
              <Total id="scope3" label={R('scope3')} kg={approvedScope3.length > 0 ? approvedScope3Kg : null}
                note={approvedScope3.length > 0 ? R('scope3Count', { count: approvedScope3.length }) : R('scope3None')} />
            </div>
            <div className="space-y-1 text-xs text-fg-secondary"><p>{t('workspace.common.uncertaintyNote')}</p>
              <p>{R('prepared', { who: personName(run.created_by, t), when: String(run.created_at).replace('T', ' ').slice(0, 16) })}{run.period_revision !== period?.revision ? ` (${R('earlier')})` : ''}</p>
              <p>{R('boundary')}: {R(run.boundary_method)}. {R('method')}: {run.methodology_version}, GWP {run.gwp_basis || '—'}. {R('inputs')}: <span className="font-mono">{(run.input_sha256 || '').slice(0, 12)}…</span></p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button variant="secondary" onClick={() => setReport({ data: runAsReport(run, { org, period, facilities: facilityName, scope3Tonnes: approvedScope3.length ? approvedScope3Kg / 1000 : null }), sha256: null })}>{R('view')}</Button>
              {can.lock && period?.status === 'OPEN' && (
                <>
                  <Button onClick={lock} disabled={action.busy || blocking.length > 0 || run.created_by === me}>{R('lock')}</Button>
                  {blocking.length > 0 && <span className="text-sm text-status-danger">{R('lockBlocked')}</span>}
                  {run.created_by === me && <span className="text-sm text-fg-secondary">{R('lockOther')}</span>}
                </>
              )}
            </div>
            {(run.exceptions || []).length > 0 && (
              <section aria-label={R('notes')} className="space-y-2">
                <h3 className="text-base font-semibold text-fg-primary">{R('notes')}</h3>
                <ul className="space-y-2">
                  {groupExceptions(run.exceptions).map((x) => (
                    <li key={x.key} data-exception={x.code} className={`rounded-lg border px-3 py-2 text-sm text-fg-primary ${x.blocking ? 'border-status-danger/50 bg-status-danger/10' : 'border-border-subtle bg-bg-canvas'}`}>
                      {x.blocking && <strong>{R('blocks')}. </strong>}
                      {t(`workspace.exception.${x.code}`, x.detail || x.code)}
                      <span className="block text-xs text-fg-secondary">{[x.activity_type && t(`workspace.activity.${x.activity_type}`, x.activity_type), R('noteCount', { count: x.count }), [...x.facilities].map((id) => facilityName[id]).filter(Boolean).join(', '), x.code].filter(Boolean).join(' · ')}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}
            {run.memo && Object.keys(run.memo).length > 0 && <p className="text-sm text-fg-secondary">{R('memo')}: {Object.entries(run.memo).map(([k, v]) => `${t(`workspace.activity.${k}`, k)} ${formatQuantity(v)} ${k.includes('kg') ? 'kg' : 'kWh'}`).join(', ')}</p>}
            {(run.excluded || []).length > 0 && <p className="text-sm text-fg-secondary">{R('excluded')}: {run.excluded.map((x) => facilityName[x.facility_id]).join(', ')}</p>}
            <details>
              <summary className="cursor-pointer py-1 text-sm font-medium text-fg-primary">{R('linesOpen', { count: lineCount })}</summary>
              <Table caption={R('lines')} rows={run.lines || []} columns={[
                { key: 'facility_id', label: t('workspace.common.facility'), render: (l) => facilityName[l.facility_id] },
                { key: 'scope', label: 'Scope', render: (l) => `${l.scope} (${l.method})` },
                { key: 'formula', label: R('formula'), render: (l) => <span className="font-mono text-xs">{l.formula}</span> },
                { key: 'factor_version', label: R('factor'), render: (l) => (l.factor_version != null ? `v${l.factor_version}` : l.factor_ref || '—') },
              ]} />
            </details>
          </div>
        )}
      </Panel>

      <Panel title={R('snapshotsTitle')} description={R('snapshotsDescription')}>
        <Loading state={snapshots} empty={R('snapshotsNone')}>
          <Table caption={R('snapshotsTitle')} rows={snapshotList} columns={[
            { key: 'revision', label: R('revision') },
            { key: 'created_at', label: R('lockedAt'), render: (s) => String(s.created_at).slice(0, 10) },
            { key: 'prepared_by', label: R('preparedBy'), render: (s) => personName(s.prepared_by, t) },
            { key: 'approved_by', label: R('lockedBy'), render: (s) => personName(s.approved_by, t) },
            { key: 'content_sha256', label: 'SHA-256', render: (s) => <span className="font-mono text-xs">{(s.content_sha256 || s.sha256 || '').slice(0, 16)}…</span> },
            { key: 'export', label: R('export'), render: (s) => (
              <div className="flex flex-wrap gap-2"><Button size="sm" onClick={() => readSnapshot(s)} disabled={action.busy}>{R('view')}</Button>
                <Button size="sm" variant="secondary" onClick={() => download(s, 'csv')}>CSV</Button>
                <Button size="sm" variant="secondary" onClick={() => download(s, 'json')}>JSON</Button></div>) },
          ]} />
        </Loading>
      </Panel>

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
    </div>
  );
}
