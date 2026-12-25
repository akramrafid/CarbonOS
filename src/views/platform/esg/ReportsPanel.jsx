// Calculation explorer, data-quality exceptions, period lock, dual-control restatement, and snapshot diff.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgDownload, esgGet, esgSend } from '../../../lib/esgApi';
import { Button, Loading, Notice, Panel, Select, Table, errorText, formatQuantity, formatTonnes, keepInAddress, personName, useAction, useEsgData } from './ui';
import ReportDocument, { runAsReport } from './reports/ReportDocument';
import { BaseYearState, EnergyBalance, Scope3Categories, Uncertainty, UncertaintyNote } from './reports/AccountingBlocks';
import RestatementPanel from './reports/RestatementPanel';

function Total({ id, label, kg, note, unc }) {
  const { t } = useTranslation();
  return (
    <div className="rounded-xl border border-border-subtle bg-bg-canvas p-4" data-run-total={id}>
      <div className="text-sm text-fg-secondary">{label}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums text-fg-primary">{kg == null ? t('workspace.reports.notReported') : formatTonnes(kg)}</div>
      {unc && kg != null && (
        <div className="mt-1 text-xs text-fg-secondary">{t('workspace.unc.label')}: <Uncertainty value={unc} />
          {unc.interval && <span className="block">{t('workspace.unc.interval', { low: formatTonnes(unc.interval.low_kg), high: formatTonnes(unc.interval.high_kg) })}</span>}</div>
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
  // The period in the link, else the one being worked on.
  const [periodId, setPeriodId] = useState((periods?.find((p) => p.id === initialPeriod) || periods?.find((p) => p.status === 'OPEN') || periods?.[0])?.id || '');
  const [report, setReport] = useState(null); // {data, sha256}: the report that is open for reading
  const [run, setRun] = useState(undefined); // undefined: still loading, null: none yet, false: could not be read
  const [runError, setRunError] = useState(null);
  const snapshots = useEsgData(periodId ? `/api/esg/periods/${periodId}/snapshots` : null);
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
      onPeriodsChanged();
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
          <div className="w-full sm:w-72"><Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); keepInAddress('period', e.target.value); setRun(undefined); }}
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
              <Total id="scope3" label={R('scope3')} kg={run.scope3?.total_kg ?? null} unc={run.scope3?.uncertainty}
                note={!run.scope3 ? t('workspace.s3.oldRun') : run.scope3.total_kg == null ? R('scope3None') : R('scope3Partial')} />
            </div>
            <div className="space-y-1 text-xs text-fg-secondary"><UncertaintyNote uncertainty={run.uncertainty} />
              <p>{R('prepared', { who: personName(run.created_by, t), when: String(run.created_at).replace('T', ' ').slice(0, 16) })}{run.period_revision !== period?.revision ? ` (${R('earlier')})` : ''}</p>
              <p>{R('boundary')}: {R(run.boundary_method)}. {R('method')}: {run.methodology_version}, GWP {run.gwp_basis || '—'}. {R('inputs')}: <span className="font-mono">{(run.input_sha256 || '').slice(0, 12)}…</span></p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button variant="secondary" onClick={() => setReport({ data: runAsReport(run, { org, period, facilities: facilityName }), sha256: null })}>{R('view')}</Button>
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
            {[['energy.title', <EnergyBalance key="energy" energy={run.energy} facilityName={facilityName} />], ['s3.title', <Scope3Categories key="s3" scope3={run.scope3} />], ['baseYear.title', <BaseYearState key="base" value={run.base_year} />]].map(([title, block]) => (
              <section key={title} aria-label={t(`workspace.${title}`)} className="space-y-2 border-t border-border-subtle pt-4">
                <h3 className="text-base font-semibold text-fg-primary">{t(`workspace.${title}`)}</h3>{block}
              </section>
            ))}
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

      <RestatementPanel key={periodId} periodId={periodId} period={period} snapshots={snapshotList} can={can} me={me}
        onReopened={() => { snapshots.reload(); onPeriodsChanged(); }} />
    </div>
  );
}
