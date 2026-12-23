'use client';

// Command Center: the executive and operational overview of one reporting period.
// Every number comes from the ESG API (calculation runs, ledger records, disclosure coverage); the browser only
// arranges them. Nothing is scored, missing values stay missing, and no reduction is claimed between periods.
import { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { esgGet } from '../../../../lib/esgApi';
import { Notice, Panel, Select, keepInAddress, useEsgData } from '../ui';
import { DataProvenanceBadge } from '../../../../components/ui/DataProvenanceBadge';
import { CONNECTIVITY_STATES, PROVENANCE_ORIGINS, VERIFICATION_STATES, createProvenanceContract } from '../../../../lib/provenance';
import { extractRunScopeTotals, summarizeDisclosureCoverage } from '../overviewHelpers';
import { sectionHref } from '../../../../config/workspaceSections';
import { latestRun } from '../calculationRuns';
import CoverageTable from './CoverageTable';
import {
  TREND_PERIOD_LIMIT, evidenceCoverage, facilityContribution, inventoryState, readinessChecklist, trendSeries, workQueue,
} from './commandCenterModel';
import {
  EvidenceCoverage, FacilityContribution, InventoryHero, ReadinessChecklist, TextLink, TrendPanel, WorkQueue,
} from './CommandCenterParts';

const ACTIVITY_PAGE = 200;
const STATUSES = ['SUBMITTED', 'DRAFT', 'REJECTED', 'APPROVED'];
const NO_ACTIVITY = { key: null, counts: null, page: null, error: null };

/** Latest calculation run for each of the given periods; one failed request marks only that period unknown. */
function useRunsByPeriod(periodIds, refreshKey) {
  const [state, setState] = useState({ runs: {}, loading: true, error: null });
  const key = periodIds.join(',');
  useEffect(() => {
    let live = true;
    const ids = key ? key.split(',') : [];
    Promise.all(ids.map((id) => latestRun(id).then((run) => [id, run], (err) => [id, undefined, err])))
      .then((results) => {
        if (!live) return;
        const runs = {};
        let error = null;
        results.forEach(([id, run, err]) => { if (err) error = err.message; else runs[id] = run; });
        setState({ runs, loading: false, error });
      });
    return () => { live = false; };
  }, [key, refreshKey]);
  return state;
}

/** Exact status counts (server totals) and one page of records for evidence coverage. */
function useActivitySummary(periodId, facilityId) {
  const [state, setState] = useState(NO_ACTIVITY);
  const key = `${periodId}|${facilityId}`;
  useEffect(() => {
    if (!periodId) return undefined;
    let live = true;
    const base = new URLSearchParams({ period_id: periodId });
    if (facilityId) base.set('facility_id', facilityId);
    const withParams = (extra) => `/api/esg/activities?${new URLSearchParams({ ...Object.fromEntries(base), ...extra })}`;
    Promise.all([
      ...STATUSES.map((status) => esgGet(withParams({ status, limit: '1' }))),
      esgGet(withParams({ limit: String(ACTIVITY_PAGE) })),
    ]).then((results) => {
      if (!live) return;
      const counts = Object.fromEntries(STATUSES.map((s, i) => [s, results[i]?.total ?? 0]));
      counts.total = STATUSES.reduce((sum, s) => sum + counts[s], 0);
      setState({ key, counts, page: results[STATUSES.length], error: null });
    }, (err) => { if (live) setState({ key, counts: null, page: null, error: err.message }); });
    return () => { live = false; };
  }, [periodId, facilityId, key]);
  return state.key === key ? state : NO_ACTIVITY; // never the counts of the period shown before
}

export default function CommandCenter({ periods, facilities, isDemoWorkspace, permissions = [] }) {
  const { t } = useTranslation();
  const searchParams = useSearchParams();
  const periodList = useMemo(() => periods || [], [periods]);
  const defaultPeriod = periodList.find((p) => p.id === searchParams.get('period'))
    || periodList.find((p) => p.status === 'OPEN') || periodList[0];
  const [periodId, setPeriodId] = useState(defaultPeriod?.id || '');
  const [facilityId, setFacilityId] = useState((facilities || []).find((f) => f.id === searchParams.get('facility'))?.id || '');
  const activePeriodId = periodList.some((p) => p.id === periodId) ? periodId : defaultPeriod?.id || '';
  const period = periodList.find((p) => p.id === activePeriodId) || null;

  const trendIds = useMemo(() => {
    const ids = [...periodList]
      .sort((a, b) => String(a.start_date || '').localeCompare(String(b.start_date || '')))
      .slice(-TREND_PERIOD_LIMIT)
      .map((p) => p.id);
    if (activePeriodId && !ids.includes(activePeriodId)) ids.push(activePeriodId);
    return ids;
  }, [periodList, activePeriodId]);

  const runs = useRunsByPeriod(trendIds, period?.status);
  const activity = useActivitySummary(activePeriodId, facilityId);
  const factorDrafts = useEsgData('/api/esg/factors?status=DRAFT&limit=1');
  const scope3 = useEsgData(activePeriodId ? `/api/esg/scope3-records?period_id=${activePeriodId}&limit=200` : null);
  const frameworks = useEsgData('/api/esg/disclosure-frameworks');
  const snapshots = useEsgData(activePeriodId ? `/api/esg/periods/${activePeriodId}/snapshots` : null);
  const fwList = Array.isArray(frameworks.data) ? frameworks.data : (frameworks.data?.items || []);
  const primaryFramework = fwList[0]?.framework || fwList[0]?.id || null;
  const disclosureReport = useEsgData(activePeriodId && primaryFramework ? `/api/esg/periods/${activePeriodId}/disclosures/${primaryFramework}` : null);

  if (!periodList.length) {
    return (
      <Panel title={t('workspace.cc.emptyTitle', 'No reporting period yet')} description={t('workspace.cc.emptyBody', 'Add a legal entity, a facility and a reporting period to start an inventory.')}>
        <TextLink href={sectionHref('organization')}>{t('workspace.cc.openSetup', 'Open Organization & Facilities')}</TextLink>
      </Panel>
    );
  }

  const run = runs.runs[activePeriodId] ?? null;
  const inventory = extractRunScopeTotals(run, scope3.data?.items || []);
  const runState = activePeriodId in runs.runs ? 'ready' : runs.error ? 'failed' : 'loading';
  const totalState = inventoryState({ runState, scope3 });
  const contribution = facilityContribution(facilities, run);
  const page = activity.page;
  const capped = Boolean(page && typeof page.total === 'number' && page.total > (page.items?.length ?? 0));
  const coverage = evidenceCoverage(page?.items || []);
  const disclosure = summarizeDisclosureCoverage(disclosureReport.data);
  const snapshotCount = Array.isArray(snapshots.data) ? snapshots.data.length : (snapshots.data?.items?.length ?? snapshots.data?.total ?? null);
  const queue = workQueue({
    counts: activity.counts,
    factorDrafts: typeof factorDrafts.data?.total === 'number' ? factorDrafts.data.total : null,
    exceptions: run?.exceptions || [],
    hasRun: inventory.hasRun,
    facilityId,
  });
  const readiness = readinessChecklist({ period, inventory: runState === 'ready' ? inventory : null, counts: activity.counts, disclosure, snapshotCount });
  const series = trendSeries(periodList.filter((p) => trendIds.includes(p.id)), runs.runs);

  const contract = createProvenanceContract({
    origin: isDemoWorkspace ? PROVENANCE_ORIGINS.DEMO_FIXTURE : PROVENANCE_ORIGINS.MODELED,
    verification: VERIFICATION_STATES.INTERNALLY_REVIEWED,
    connectivity: CONNECTIVITY_STATES.CONNECTED,
    observedAt: inventory.createdAt,
    maxAgeMs: null,
    lineage: { sourceSystem: 'carbonos-esg-ledger', methodology: inventory.methodologyVersion, evidenceRef: inventory.inputSha256 },
  });

  return (
    <div className="space-y-6" data-command-center>
      <Notice error={runs.error || scope3.error || activity.error} />

      <section aria-label={t('workspace.cc.contextTitle', 'Period and facility')} className="flex flex-wrap items-end justify-between gap-4 rounded-2xl border border-border-subtle bg-bg-surface p-4">
        <div className="flex flex-wrap items-end gap-3">
          <div className="w-full sm:w-72">
            <Select
              label={t('workspace.cc.period', 'Reporting period')}
              value={activePeriodId}
              onChange={(e) => { setPeriodId(e.target.value); keepInAddress('period', e.target.value); }}
              options={periodList.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])}
            />
          </div>
          <div className="w-full sm:w-60">
            <Select
              label={t('workspace.cc.facilityFilter', 'Facility')}
              value={facilityId}
              onChange={(e) => { setFacilityId(e.target.value); keepInAddress('facility', e.target.value); }}
              options={[['', t('workspace.cc.allFacilities', 'All facilities')], ...(facilities || []).map((f) => [f.id, f.name])]}
            />
          </div>
        </div>
        <div className="flex min-h-[5.25rem] w-full flex-col items-start gap-1 text-[11px] text-fg-secondary lg:w-[31rem] lg:items-end">
          <DataProvenanceBadge
            contract={contract}
            label={isDemoWorkspace ? t('workspace.cc.provDemo', 'Demo sample') : t('workspace.cc.provCalculated', 'Calculated · approved records')}
          />
          {inventory.hasRun ? (
            <span className="font-mono">
              {t('workspace.cc.runLine', 'Run')} {String(inventory.runId).slice(0, 8)} · {inventory.methodologyVersion || '—'} · GWP {inventory.gwpBasis || '—'}
              {inventory.inputSha256 ? ` · SHA-256 ${inventory.inputSha256.slice(0, 12)}…` : ''}
            </span>
          ) : null}
          <span>{t('workspace.cc.notAssured', 'Internal calculation. Not externally assured or verified.')}</span>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-12">
        <InventoryHero inventory={inventory} period={period} state={totalState} />
        <ReadinessChecklist items={readiness} />
        <CoverageTable periodId={activePeriodId} facilities={facilities} facilityId={facilityId} />
        <WorkQueue items={queue} permissions={permissions} />
        <TrendPanel series={series} state={runs.loading ? 'loading' : runs.error ? 'failed' : 'ready'} />
        <FacilityContribution contribution={contribution} state={runState} selectedFacility={facilityId} onSelect={setFacilityId} />
        <EvidenceCoverage coverage={coverage} capped={capped} state={page ? 'ready' : activity.error ? 'failed' : 'loading'} href={sectionHref('evidence')} />
      </div>

      <p className="text-xs text-fg-secondary">
        {t('workspace.cc.exportsNote', 'Reports and exports are produced from locked, reproducible snapshots.')}{' '}
        <TextLink href={sectionHref('periods')}>{t('workspace.cc.openPeriods', 'Open Reporting Periods')}</TextLink>
      </p>
    </div>
  );
}
