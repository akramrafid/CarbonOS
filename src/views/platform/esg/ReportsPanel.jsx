// A reporting period from its records to the locked report: what is still open, the calculation, the lock by a second
// person, the reports that never change, and reopening. The service decides whether each step is allowed.
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../components/ui/Dialog';
import { FilterBar } from '../../../components/ui/FilterBar';
import { LoadingState } from '../../../components/ui/States';
import { StepFlow } from '../../../components/ui/StepFlow';
import { sectionHref } from '../../../config/workspaceSections';
import { esgDownload, esgGet, esgSend } from '../../../lib/esgApi';
import { Button, Loading, Notice, Panel, Select, Table, errorText, keepInAddress, personName, useAction, useEsgData } from './ui';
import ReportDocument, { runAsReport } from './reports/ReportDocument';
import RestatementPanel from './reports/RestatementPanel';
import { RunDetails, RunNotes, RunTotals } from './reports/RunResult';
import { periodSteps } from './reports/periodSteps';
import { formatMoment } from '../../../lib/format';

const OPEN_STATES = ['DRAFT', 'SUBMITTED', 'REJECTED'];

/** How many records of the period are not finished. One number that cannot be read leaves all of them unknown. */
function useOpenRecords(periodId) {
  const [state, setState] = useState({ periodId: null, counts: null });
  useEffect(() => {
    let live = true;
    Promise.all(OPEN_STATES.map((status) => esgGet(`/api/esg/activities?${new URLSearchParams({ period_id: periodId, status, limit: '1' })}`)))
      .then((pages) => { if (live) setState({ periodId, counts: Object.fromEntries(OPEN_STATES.map((s, i) => [s, pages[i].total])) }); }, () => { if (live) setState({ periodId, counts: null }); });
    return () => { live = false; };
  }, [periodId]);
  return state.periodId === periodId ? state.counts : null;
}

function Steps({ period, run, snapshots }) {
  const { t } = useTranslation();
  const P = (key, options) => t(`workspace.periodPage.${key}`, options);
  const counts = useOpenRecords(period.id);
  const coverage = useEsgData(`/api/esg/periods/${period.id}/coverage`);
  const link = (id, href) => <Link href={href} className="font-semibold text-accent underline underline-offset-4">{P(`open.${id}`)}</Link>;
  const actions = {
    review: (s) => s.count > 0 && link('review', sectionHref('ledger', { period: period.id, status: counts.REJECTED > 0 ? 'REJECTED' : 'DRAFT' })),
    evidence: (s) => s.count > 0 && link('evidence', sectionHref('overview', { period: period.id })),
    approvals: (s) => s.count > 0 && link('approvals', sectionHref('ledger', { period: period.id, status: 'SUBMITTED' })),
    report: (s) => s.count > 0 && link('report', '#locked-reports'),
  };
  return (
    <Panel title={P('stepsTitle')}>
      <StepFlow columns label={P('stepsTitle')} steps={periodSteps({ period, counts, coverage: coverage.data, run, snapshots }).map((s) => ({
        ...s, title: P(`steps.${s.id}`), action: actions[s.id]?.(s) || null,
        detail: P(`detail.${s.id}.${s.reason || (s.state === 'current' ? 'todo' : s.state)}`, { count: s.count, revision: period.revision, defaultValue: '' }),
      }))} />
    </Panel>
  );
}

export default function ReportsPanel({ org, can, me, periods, facilities, initialPeriod, onPeriodsChanged }) {
  const { t, i18n } = useTranslation();
  const R = (key, options) => t(`workspace.reports.${key}`, options);
  const P = (key, options) => t(`workspace.periodPage.${key}`, options);
  // The period in the link, else the one being worked on.
  const [periodId, setPeriodId] = useState((periods?.find((p) => p.id === initialPeriod) || periods?.find((p) => p.status === 'OPEN') || periods?.[0])?.id || '');
  const [report, setReport] = useState(null); // {data, sha256}: the report that is open for reading
  const [run, setRun] = useState(undefined); // undefined: still loading, null: none yet, false: could not be read
  const [runError, setRunError] = useState(null);
  const [locking, setLocking] = useState(false);
  const snapshots = useEsgData(periodId ? `/api/esg/periods/${periodId}/snapshots` : null);
  const action = useAction();
  const period = (periods || []).find((p) => p.id === periodId);
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));

  // Show the latest run for the period so a second person can review and approve it.
  useEffect(() => {
    if (!periodId) return undefined;
    let live = true;
    esgGet(`/api/esg/periods/${periodId}/calculations?limit=1`)
      .then((list) => (list.items[0] ? esgGet(`/api/esg/calculations/${list.items[0].id}`) : null))
      .then((latest) => live && setRun(latest), (e) => { if (live) { setRun(false); setRunError(errorText(e)); } });
    return () => { live = false; };
  }, [periodId, period?.status, period?.revision]);

  if (!periods?.length) return <Panel title={R('title')}><p className="text-ui text-fg-secondary">{R('setupFirst')}</p></Panel>;

  const snapshotList = Array.isArray(snapshots.data) ? snapshots.data : snapshots.data?.items || [];
  const calculate = async () => {
    const created = await action.run(() => esgSend('POST', `/api/esg/periods/${periodId}/calculate`), R('done'));
    if (created) setRun((await action.run(() => esgGet(`/api/esg/calculations/${created.id}`), R('done'))) ?? null);
  };

  const lock = async () => {
    const locked = await action.run(() => esgSend('POST', `/api/esg/periods/${periodId}/lock`, { calculation_run_id: run.id }), R('lockedDone'));
    setLocking(false);
    if (!locked) return;
    snapshots.reload();
    onPeriodsChanged();
  };

  const download = async (snap, format) => {
    const file = await action.run(() => esgDownload(`/api/esg/snapshots/${snap.id}/export?format=${format}`));
    if (!file) return;
    const url = URL.createObjectURL(new Blob([file.text], { type: format === 'csv' ? 'text/csv' : 'application/json' }));
    Object.assign(document.createElement('a'), { href: url, download: `esg-report-${period.name}-r${snap.revision}.${format}` }).click();
    URL.revokeObjectURL(url);
  };

  const readSnapshot = async (snap) => {
    const file = await action.run(() => esgDownload(`/api/esg/snapshots/${snap.id}/export?format=json`));
    if (file) setReport({ data: JSON.parse(file.text), sha256: snap.content_sha256 });
  };

  if (report) return <ReportDocument report={report.data} sha256={report.sha256} canReview={can.review} onClose={() => setReport(null)} />;

  const open = period?.status === 'OPEN';
  const blocking = (run?.exceptions || []).some((x) => x.blocking);
  return (
    <div className="space-y-8">
      <FilterBar label={R('title')} end={can.write && open && <Button variant="primary" onClick={calculate} disabled={action.busy}>{R(action.busy ? 'running' : 'run')}</Button>}>
        <Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); keepInAddress('period', e.target.value); setRun(undefined); }}
          options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} />
      </FilterBar>
      {(action.error || action.message) && <Notice error={action.error} message={action.message} />}
      <Steps key={`${period.id}-${period.status}-${period.revision}`} period={period} run={run === false ? undefined : run} snapshots={snapshots.data ? snapshotList : null} />

      <Panel title={P('runTitle')} description={open ? R('description') : R('locked', { revision: period.revision })}
        actions={run && (
          <div className="flex flex-wrap items-center gap-3">
            <Button onClick={() => setReport({ data: runAsReport(run, { org, period, facilities: facilityName }), sha256: null })}>{R('view')}</Button>
            {can.lock && open && <Button onClick={() => setLocking(true)} disabled={action.busy || blocking || run.created_by === me}>{R('lock')}</Button>}
          </div>
        )}>
        {can.lock && open && run && (blocking || run.created_by === me) && <p className="text-ui text-fg-secondary">{R(blocking ? 'lockBlocked' : 'lockOther')}</p>}
        {run === undefined && <div className="min-h-[60vh]"><LoadingState rows={6} /></div>}
        {run === false && <Notice error={runError} />}
        {run === null && !action.busy && <p className="text-ui text-fg-secondary">{R('none')}</p>}
        {run && <RunTotals run={run} period={period} />}
      </Panel>

      {run && <RunNotes run={run} facilityName={facilityName} />}

      <Panel id="locked-reports" title={R('snapshotsTitle')} description={R('snapshotsDescription')}>
        <Loading state={snapshots} empty={R('snapshotsNone')}>
          <Table caption={R('snapshotsTitle')} rows={snapshotList} columns={[
            { key: 'revision', label: R('revision') },
            { key: 'created_at', label: R('lockedAt'), render: (s) => formatMoment(s.created_at, i18n.language) },
            { key: 'prepared_by', label: R('preparedBy'), render: (s) => personName(s.prepared_by, t) },
            { key: 'approved_by', label: R('lockedBy'), render: (s) => personName(s.approved_by, t) },
            { key: 'content_sha256', label: 'SHA-256', render: (s) => <span className="font-mono text-caption">{(s.content_sha256 || s.sha256 || '').slice(0, 16)}…</span> },
            { key: 'export', label: R('export'), align: 'right', render: (s) => (
              <div className="flex flex-wrap gap-2 sm:justify-end"><Button size="sm" onClick={() => readSnapshot(s)} disabled={action.busy}>{R('view')}</Button>
                <Button size="sm" variant="ghost" onClick={() => download(s, 'csv')}>CSV</Button>
                <Button size="sm" variant="ghost" onClick={() => download(s, 'json')}>JSON</Button></div>) },
          ]} />
        </Loading>
      </Panel>

      <RestatementPanel key={periodId} periodId={periodId} period={period} snapshots={snapshotList} can={can} me={me}
        onReopened={() => { snapshots.reload(); onPeriodsChanged(); }} />

      {run && <RunDetails run={run} facilityName={facilityName} />}

      {locking && (
        <Dialog onClose={() => setLocking(false)} title={P('lockTitle')} footer={<>
          <Button variant="ghost" onClick={() => setLocking(false)}>{P('lockCancel')}</Button>
          <Button onClick={lock} disabled={action.busy}>{R('lock')}</Button></>}>
          <div className="space-y-4 text-ui text-fg-primary"><p>{P('lockBody', { period: period.name })}</p>
            <p className="text-caption text-fg-secondary">{R('prepared', { who: personName(run.created_by, t), when: formatMoment(run.created_at, i18n.language) })}. {t('workspace.report.notAssured')}</p></div>
        </Dialog>
      )}
    </div>
  );
}
