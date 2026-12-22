// Calculation explorer, data-quality exceptions, period lock, dual-control restatement, and snapshot diff.
import { useEffect, useState } from 'react';
import { esgDownload, esgGet, esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, useAction, useEsgData } from './ui';

const tonnes = (kg) => (kg == null ? null : (Number(kg) / 1000).toLocaleString(undefined, { maximumFractionDigits: 3 }));

const RESTATEMENT_TRIGGERS = [
  ['ERROR_CORRECTION', 'Error correction (invoice / meter / factor fix)'],
  ['STRUCTURAL_CHANGE', 'Structural change (acquisition / divestment / boundary)'],
  ['METHODOLOGY_UPDATE', 'Methodology or emission-factor update'],
  ['AUDITOR_FINDING', 'External verifier / auditor finding'],
];

const DELTA_LABELS = [
  ['scope1_tco2e', 'Scope 1 (tCO₂e)'],
  ['scope2_location_tco2e', 'Scope 2 — location-based (tCO₂e)'],
  ['scope2_market_tco2e', 'Scope 2 — market-based (tCO₂e)'],
  ['scope3_tco2e', 'Scope 3 value chain (tCO₂e)'],
  ['total_scope1_2_location_tco2e', 'Scope 1 + 2 location total (tCO₂e)'],
  ['energy_total_mwh', 'Total energy consumption (MWh)'],
];

function Total({ label, kg, note, unc }) {
  const coverage = unc?.coverage_pct != null && Number(unc.coverage_pct) < 100 ? `, covers ${unc.coverage_pct}% of emissions` : '';
  return (
    <div className="rounded-xl border border-mist/20 bg-carbon/50 p-4">
      <div className="font-mono text-[11px] uppercase tracking-wider text-mist">{label}</div>
      <div className="mt-1 text-2xl text-registry">{kg == null ? 'Not reported' : `${tonnes(kg)} tCO₂e`}</div>
      {unc?.uncertainty_pct != null && (
        <div className="mt-1 text-xs text-mist">±{unc.uncertainty_pct}% (95 %, IPCC Approach 1{coverage})</div>
      )}
      {note && <div className="mt-1 text-xs text-mist">{note}</div>}
    </div>
  );
}

export default function ReportsPanel({ can, me, periods, facilities, onPeriodsChanged }) {
  const [periodId, setPeriodId] = useState(periods?.[0]?.id || '');
  const [run, setRun] = useState(null);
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
      .then((latest) => live && setRun(latest), () => live && setRun(null));
    return () => { live = false; };
  }, [periodId, period?.status, period?.revision]);

  if (!periods?.length) return <Panel title="Calculation & reports"><p className="text-sm text-mist">Create a reporting period first.</p></Panel>;

  const snapshotList = Array.isArray(snapshots.data) ? snapshots.data : snapshots.data?.items || [];
  const reqList = restatementReqs.data?.items || [];
  const approvedScope3 = (scope3Records.data?.items || []).filter((r) => r.status === 'APPROVED');
  const approvedScope3Kg = approvedScope3.reduce((sum, r) => sum + Number(r.emissions_kg || 0), 0);

  const calculate = async () => {
    const created = await action.run(() => esgSend('POST', `/api/esg/periods/${periodId}/calculate`), 'Calculation complete.');
    if (created) setRun(await action.run(() => esgSend('GET', `/api/esg/calculations/${created.id}`)));
  };

  const lock = async () => {
    if (await action.run(() => esgSend('POST', `/api/esg/periods/${periodId}/lock`, { calculation_run_id: run.id }),
      'Period locked and report snapshot recorded.')) {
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
      'Dual-control restatement request submitted. An independent reviewer must approve before reopening.',
    );
    if (created) {
      form.reset();
      restatementReqs.reload();
    }
  };

  const approveRestatement = async (reqId) => {
    if (await action.run(
      () => esgSend('POST', `/api/esg/restatement-requests/${reqId}/approve`, { comment: 'Approved under dual control' }),
      'Restatement approved: period reopened as a new revision while earlier snapshots remain immutable.',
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
      'Restatement request rejected. Period remains locked.',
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

  const blocking = run?.exceptions?.filter((x) => x.blocking) || [];
  const hasPendingRestateReq = reqList.some((r) => r.status === 'PENDING' && r.from_revision === period?.revision);

  return (
    <div className="space-y-6">
      <Notice error={action.error} message={action.message} />
      <Panel title="Calculation" description="Scope 1, Scope 2, and approved Scope 3 records. Every line shows its formula and factor version."
        actions={<div className="flex flex-wrap items-end gap-3">
          <div className="w-full sm:w-56"><Select label="Reporting period" value={periodId} onChange={(e) => { setPeriodId(e.target.value); setRun(null); setCmpFromRev(''); setCmpToRev(''); }}
            options={periods.map((p) => [p.id, `${p.name} (${p.status})`])} /></div>
          {can.write && period?.status === 'OPEN' && <Button onClick={calculate} disabled={action.busy}>Run calculation</Button>}
        </div>}>
        {period?.status === 'LOCKED' && <p className="text-sm text-fg-secondary">This period is locked (revision {period.revision}). Its immutable snapshots and restatement controls are below.</p>}
        {run && (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Total label="Scope 1" kg={run.scope1_kg} unc={run.uncertainty?.scope1} />
              <Total label="Scope 2 — location-based" kg={run.scope2_location_kg} unc={run.uncertainty?.scope2_location} />
              <Total label="Scope 2 — market-based" kg={run.scope2_market_kg} unc={run.uncertainty?.scope2_market}
                note={run.scope2_market_kg == null ? 'Missing market-based inputs for some electricity; not estimated.'
                  : (run.exceptions || []).some((x) => x.code === 'MARKET_FALLBACK_GRID_AVERAGE')
                    ? 'Grid-average fallback for some electricity (no qualifying instrument, supplier rate or residual mix); disclosed in the report.'
                    : null} />
              <Total
                label="Scope 3 — approved value chain"
                kg={approvedScope3.length > 0 ? approvedScope3Kg : null}
                note={approvedScope3.length > 0 ? `${approvedScope3.length} approved Scope 3 record(s) rolled into locked snapshot.` : 'No approved Scope 3 records in this period.'}
              />
            </div>
            <p className="text-xs text-fg-secondary">Prepared by {run.created_by} at {run.created_at}{run.period_revision !== period?.revision ? ' (earlier revision)' : ''}.</p>
            <p className="text-xs text-fg-secondary">
              Boundary: {(run.boundary_method || '').replace('_', ' ')} · Methodology {run.methodology_version} · GWP {run.gwp_basis || 'not recorded'} · Inputs {(run.input_sha256 || '').slice(0, 12)}… ·{' '}
              {approvedScope3.length > 0 ? `Scope 3 included (${approvedScope3.length} approved).` : 'No approved Scope 3 records.'}
            </p>
            {(run.exceptions || []).length > 0 && (
              <Table caption="Data-quality exceptions" rowKey="key" rows={run.exceptions.map((x, i) => ({ ...x, key: i }))} columns={[
                { key: 'code', label: 'Exception', render: (x) => <span className={x.blocking ? 'text-red-700 dark:text-red-300' : 'text-amber-800 dark:text-amber-300'}>{x.code}{x.blocking ? ' (blocks lock)' : ''}</span> },
                { key: 'activity_type', label: 'Activity' },
                { key: 'facility_id', label: 'Facility', render: (x) => facilityName[x.facility_id] },
                { key: 'detail', label: 'Detail' },
              ]} />
            )}
            {run.memo && Object.keys(run.memo).length > 0 && <p className="text-sm text-fg-secondary">Memo items (not in totals): {Object.entries(run.memo).map(([k, v]) => `${k} ${Number(v).toLocaleString()} ${k.includes('kg') ? 'kg' : 'kWh'}`).join(', ')}</p>}
            {(run.excluded || []).length > 0 && <p className="text-sm text-fg-secondary">Excluded by boundary: {run.excluded.map((x) => facilityName[x.facility_id]).join(', ')}</p>}
            <Table caption="Calculation lines" rows={run.lines || []} columns={[
              { key: 'facility_id', label: 'Facility', render: (l) => facilityName[l.facility_id] },
              { key: 'scope', label: 'Scope', render: (l) => `${l.scope} (${l.method})` },
              { key: 'formula', label: 'Formula', render: (l) => <span className="font-mono text-xs">{l.formula}</span> },
              { key: 'factor_version', label: 'Factor', render: (l) => (l.factor_version != null ? `v${l.factor_version}` : l.factor_ref || '—') },
            ]} />
            {can.lock && period?.status === 'OPEN' && (
              <div className="flex flex-wrap items-center gap-3">
                <Button onClick={lock} disabled={action.busy || blocking.length > 0 || run.created_by === me}>Approve & lock period</Button>
                {blocking.length > 0 && <span className="text-xs text-red-700 dark:text-red-300">Resolve blocking exceptions first.</span>}
                {run.created_by === me && <span className="text-xs text-fg-secondary">Another person must approve a calculation you ran.</span>}
              </div>
            )}
          </div>
        )}
      </Panel>

      <Panel title="Report snapshots" description="Locked, content-addressed reports. Exporting the same snapshot always produces identical files. Internal calculation — not external assurance.">
        <Loading state={snapshots} empty="No locked reports for this period yet.">
          <Table caption="Report snapshots" rows={snapshotList} columns={[
            { key: 'revision', label: 'Revision', render: (s) => `r${s.revision}` },
            { key: 'created_at', label: 'Locked at' },
            { key: 'prepared_by', label: 'Prepared by' },
            { key: 'approved_by', label: 'Approved by' },
            { key: 'content_sha256', label: 'SHA-256', render: (s) => <span className="font-mono text-xs">{(s.content_sha256 || s.sha256 || '').slice(0, 16)}…</span> },
            { key: 'export', label: 'Export', render: (s) => (
              <div className="flex gap-2"><Button variant="secondary" onClick={() => download(s, 'csv')}>CSV</Button>
                <Button variant="secondary" onClick={() => download(s, 'json')}>JSON</Button></div>) },
          ]} />
        </Loading>
        <p className="text-xs text-mist">Period status: <StatusBadge status={period?.status} /> · Current revision: r{period?.revision || 1}</p>
      </Panel>

      <Panel
        title="Dual-control period restatement"
        description="Reopening a LOCKED period requires a formal request citing the GHG Protocol trigger category and approval by an independent reviewer. All earlier locked snapshots remain immutable."
      >
        {can.admin && period?.status === 'LOCKED' && !hasPendingRestateReq && (
          <form onSubmit={requestRestatement} className="grid gap-3 sm:grid-cols-[240px_1fr_auto] sm:items-end" aria-label="Request period restatement">
            <Select label="Trigger category" name="trigger_category" options={RESTATEMENT_TRIGGERS} required />
            <Input label="Justification & evidence reference" name="reason" required maxLength={2000} placeholder="Cite revised utility bill, boundary change, or verifier finding" />
            <Button type="submit" variant="secondary" disabled={action.busy}>Request restatement</Button>
          </form>
        )}
        {hasPendingRestateReq && period?.status === 'LOCKED' && (
          <p className="text-xs text-amber-800 dark:text-amber-300">
            A restatement request for revision r{period.revision} is awaiting independent reviewer sign-off below.
          </p>
        )}

        <Loading state={restatementReqs} empty="No restatement requests recorded for this period.">
          <Table
            caption="Period restatement requests"
            rows={reqList}
            columns={[
              {
                key: 'from_revision',
                label: 'Revisions',
                render: (r) => <span className="font-mono text-xs">r{r.from_revision} → {r.to_revision ? `r${r.to_revision}` : 'pending'}</span>,
              },
              { key: 'trigger_category', label: 'Trigger', render: (r) => <span className="font-mono text-xs">{r.trigger_category}</span> },
              {
                key: 'reason',
                label: 'Reason & Prior Hash',
                render: (r) => (
                  <div>
                    <div>{r.reason}</div>
                    {r.prior_snapshot_sha256 && (
                      <div className="font-mono text-[11px] text-fg-muted">Prior SHA-256: {r.prior_snapshot_sha256.slice(0, 16)}…</div>
                    )}
                    {r.review_comment && (
                      <div className="text-xs text-fg-secondary">Reviewer note: {r.review_comment}</div>
                    )}
                  </div>
                ),
              },
              {
                key: 'status',
                label: 'Status',
                render: (r) => (
                  <div className="space-y-1">
                    <StatusBadge status={r.status === 'PENDING' ? 'SUBMITTED' : r.status} />
                    <div className="text-[11px] text-fg-muted">Requested: {r.requested_by}</div>
                    {r.reviewed_by && <div className="text-[11px] text-fg-muted">Reviewed: {r.reviewed_by}</div>}
                  </div>
                ),
              },
              {
                key: 'workflow',
                label: 'Dual-control sign-off',
                render: (r) => {
                  if (r.status !== 'PENDING' || !can.review) return <span className="text-xs text-fg-muted">—</span>;
                  const isSelf = r.requested_by === me;
                  return (
                    <div className="space-y-2">
                      <div className="flex flex-wrap gap-2">
                        <Button size="sm" disabled={action.busy || isSelf} onClick={() => approveRestatement(r.id)}>
                          Approve & reopen
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          disabled={action.busy || isSelf}
                          onClick={() => setRejectingReqId(rejectingReqId === r.id ? null : r.id)}
                        >
                          Reject
                        </Button>
                      </div>
                      {isSelf && <div className="text-[11px] text-fg-secondary">Independent reviewer required</div>}
                      {rejectingReqId === r.id && !isSelf && (
                        <div className="flex flex-col gap-2 pt-1">
                          <Input
                            label="Rejection comment"
                            value={rejectComment}
                            onChange={(e) => setRejectComment(e.target.value)}
                            placeholder="Explain why restatement is denied"
                          />
                          <Button size="sm" variant="secondary" disabled={action.busy || !rejectComment.trim()} onClick={() => rejectRestatement(r.id)}>
                            Confirm reject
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

      {snapshotList.length >= 2 && (
        <Panel
          title="Revision comparison (immutable snapshot delta)"
          description="Side-by-side numeric delta between two locked revisions of this reporting period."
          actions={
            <div className="flex flex-wrap items-end gap-3">
              <div className="w-36">
                <Select
                  label="From revision"
                  value={cmpFromRev || String(snapshotList[snapshotList.length - 2]?.revision || '')}
                  onChange={(e) => setCmpFromRev(e.target.value)}
                  options={snapshotList.map((s) => [String(s.revision), `r${s.revision}`])}
                />
              </div>
              <div className="w-36">
                <Select
                  label="To revision"
                  value={cmpToRev || String(snapshotList[snapshotList.length - 1]?.revision || '')}
                  onChange={(e) => setCmpToRev(e.target.value)}
                  options={snapshotList.map((s) => [String(s.revision), `r${s.revision}`])}
                />
              </div>
            </div>
          }
        >
          <Loading state={revisionDiff} empty="Select two distinct revisions to compare.">
            {revisionDiff.data?.comparable ? (
              <div className="space-y-3">
                <p className="text-xs text-fg-secondary">
                  Comparing r{revisionDiff.data.from_snapshot.revision} ({revisionDiff.data.from_snapshot.content_sha256.slice(0, 12)}…) → r{revisionDiff.data.to_snapshot.revision} ({revisionDiff.data.to_snapshot.content_sha256.slice(0, 12)}…)
                </p>
                <Table
                  caption="Revision emissions delta"
                  rowKey="metric"
                  rows={DELTA_LABELS.map(([key, label]) => ({
                    metric: label,
                    ...(revisionDiff.data.deltas?.[key] || {}),
                  }))}
                  columns={[
                    { key: 'metric', label: 'Metric' },
                    { key: 'from', label: `r${revisionDiff.data.from_snapshot.revision}`, render: (r) => r.from ?? 'Not reported' },
                    { key: 'to', label: `r${revisionDiff.data.to_snapshot.revision}`, render: (r) => r.to ?? 'Not reported' },
                    { key: 'delta', label: 'Delta', render: (r) => (r.delta != null ? <span className="font-mono text-xs font-semibold">{Number(r.delta) > 0 ? `+${r.delta}` : r.delta}</span> : '—') },
                    { key: 'delta_pct', label: 'Delta %', render: (r) => (r.delta_pct != null ? <span className="font-mono text-xs">{Number(r.delta_pct) > 0 ? `+${r.delta_pct}%` : `${r.delta_pct}%`}</span> : '—') },
                  ]}
                />
              </div>
            ) : (
              <p className="text-sm text-fg-secondary">{revisionDiff.data?.message || 'Select two distinct revisions to compare.'}</p>
            )}
          </Loading>
        </Panel>
      )}
    </div>
  );
}
