'use client';

// Command Center: one reporting period on one screen. In this order it answers what was emitted, how sure that is, what
// needs a person, how complete the data is and what the other periods show. Every figure is the accounting service's
// own; the browser arranges and never adds up.
import { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { esgGet } from '../../../../lib/esgApi';
import { Button, Notice, Panel, Select, errorText, keepInAddress, useEsgData } from '../ui';
import { FilterBar } from '../../../../components/ui/FilterBar';
import { EvidenceDrawer } from '../../../../components/ui/EvidenceDrawer';
import { extractRunScopeTotals, summarizeDisclosureCoverage } from '../overviewHelpers';
import { sectionHref } from '../../../../config/workspaceSections';
import { latestRun } from '../calculationRuns';
import CoverageTable from './CoverageTable';
import { TREND_PERIOD_LIMIT, evidenceCoverage, readinessChecklist, workQueue } from './commandCenterModel';
import { Facilities, Inventory, LatestActivity, Opening, Readiness, Records, RunEvidence, Scope3Availability, TextLink, Uncertainties, WorkQueue } from './CommandCenterParts';

const ACTIVITY_PAGE = 200;
const STATUSES = ['SUBMITTED', 'DRAFT', 'REJECTED', 'APPROVED'];
const NO_ACTIVITY = { key: null, counts: null, page: null, error: null };

/** Latest calculation of each period; one failed request marks only that period unknown. */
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
        results.forEach(([id, run, err]) => { if (err) error = errorText(err); else runs[id] = run; });
        setState({ runs, loading: false, error });
      });
    return () => { live = false; };
  }, [key, refreshKey]);
  return state;
}

/** Exact counts per state from the service, and one page of records to count evidence references in. */
function useActivitySummary(periodId, facilityId) {
  const [state, setState] = useState(NO_ACTIVITY);
  const key = `${periodId}|${facilityId}`;
  useEffect(() => {
    if (!periodId) return undefined;
    let live = true;
    const read = (extra) => esgGet(`/api/esg/activities?${new URLSearchParams({ period_id: periodId, ...(facilityId ? { facility_id: facilityId } : {}), ...extra })}`);
    Promise.all([...STATUSES.map((status) => read({ status, limit: '1' })), read({ limit: String(ACTIVITY_PAGE) })]).then((results) => {
      if (!live) return;
      const counts = Object.fromEntries(STATUSES.map((s, i) => [s, results[i]?.total ?? 0]));
      counts.total = STATUSES.reduce((sum, s) => sum + counts[s], 0);
      setState({ key, counts, page: results[STATUSES.length], error: null });
    }, (err) => { if (live) setState({ key, counts: null, page: null, error: errorText(err) }); });
    return () => { live = false; };
  }, [periodId, facilityId, key]);
  return state.key === key ? state : NO_ACTIVITY; // never the counts of the period shown before
}

export { Opening };

export default function CommandCenter({ periods, facilities, isDemoWorkspace, permissions = [] }) {
  const { t } = useTranslation();
  const C = (key, options) => t(`workspace.cc.${key}`, options);
  const searchParams = useSearchParams();
  const periodList = useMemo(() => periods || [], [periods]);
  const defaultPeriod = periodList.find((p) => p.id === searchParams.get('period')) || periodList.find((p) => p.status === 'OPEN') || periodList[0];
  const [periodId, setPeriodId] = useState(defaultPeriod?.id || '');
  const [facilityId, setFacilityId] = useState((facilities || []).find((f) => f.id === searchParams.get('facility'))?.id || '');
  const [evidenceOpen, setEvidenceOpen] = useState(false);
  const activePeriodId = periodList.some((p) => p.id === periodId) ? periodId : defaultPeriod?.id || '';
  const period = periodList.find((p) => p.id === activePeriodId) || null;

  const shownPeriods = useMemo(() => {
    const recent = [...periodList].sort((a, b) => String(b.start_date || '').localeCompare(String(a.start_date || ''))).slice(0, TREND_PERIOD_LIMIT);
    return period && !recent.includes(period) ? [...recent.slice(0, -1), period] : recent;
  }, [periodList, period]);

  const runs = useRunsByPeriod(shownPeriods.map((p) => p.id), period?.status);
  const activity = useActivitySummary(activePeriodId, facilityId);
  const factorDrafts = useEsgData('/api/esg/factors?status=DRAFT&limit=1');
  const frameworks = useEsgData('/api/esg/disclosure-frameworks');
  const snapshots = useEsgData(activePeriodId ? `/api/esg/periods/${activePeriodId}/snapshots` : null);
  const framework = (Array.isArray(frameworks.data) ? frameworks.data : frameworks.data?.items || [])[0]?.framework || null;
  const disclosureReport = useEsgData(activePeriodId && framework ? `/api/esg/periods/${activePeriodId}/disclosures/${framework}` : null);

  if (!periodList.length) {
    return (
      <Panel title={C('emptyTitle')} description={C('emptyBody')}>
        <TextLink href={sectionHref('organization')}>{C('openSetup')}</TextLink>
      </Panel>
    );
  }

  const run = runs.runs[activePeriodId] ?? null;
  const runState = activePeriodId in runs.runs ? 'ready' : runs.error ? 'failed' : 'loading';
  const inventory = extractRunScopeTotals(run);
  const page = activity.page;
  const capped = Boolean(page && typeof page.total === 'number' && page.total > (page.items?.length ?? 0));
  const snapshotCount = Array.isArray(snapshots.data) ? snapshots.data.length : (snapshots.data?.items?.length ?? snapshots.data?.total ?? null);
  const queue = workQueue({
    counts: activity.counts,
    factorDrafts: typeof factorDrafts.data?.total === 'number' ? factorDrafts.data.total : null,
    exceptions: run?.exceptions || [],
    hasRun: inventory.hasRun,
    facilityId,
  });
  const readiness = readinessChecklist({
    period, inventory: runState === 'ready' ? inventory : null, counts: activity.counts, disclosure: summarizeDisclosureCoverage(disclosureReport.data), snapshotCount,
  });
  const evidence = <RunEvidence run={run} state={runState} period={period} isDemo={isDemoWorkspace} />;

  return (
    <div data-command-center>
      <FilterBar label={C('contextTitle')} className="mb-5"
        end={<Button className="3xl:hidden" disabled={!run} onClick={() => setEvidenceOpen(true)}>{C('howCalculated')}</Button>}>
        <Select label={C('period')} value={activePeriodId} onChange={(e) => { setPeriodId(e.target.value); keepInAddress('period', e.target.value); }}
          options={periodList.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} />
        <Select label={C('facilityFilter')} value={facilityId} onChange={(e) => { setFacilityId(e.target.value); keepInAddress('facility', e.target.value); }}
          options={[['', C('allFacilities')], ...(facilities || []).map((f) => [f.id, f.name])]} />
      </FilterBar>
      <div className="mb-5 empty:hidden"><Notice error={runs.error || activity.error} /></div>

      <div className="grid gap-8 xl:grid-cols-12">
        <div className="min-w-0 space-y-8 xl:col-span-8 3xl:col-span-6">
          <Inventory run={run} state={runState} periods={shownPeriods} runs={runs} period={period} isDemo={isDemoWorkspace} />
          <CoverageTable periodId={activePeriodId} facilities={facilities} facilityId={facilityId} />
          <Facilities run={run} state={runState} facilities={facilities} period={period} />
        </div>
        <div className="min-w-0 space-y-8 xl:col-span-4 3xl:col-span-3">
          <WorkQueue items={queue} permissions={permissions} />
          <Readiness items={readiness} />
          <Records counts={activity.counts} evidence={page ? evidenceCoverage(page.items || []) : null} capped={capped} failed={Boolean(activity.error)} />
          <Scope3Availability run={run} state={runState} />
        </div>
        {/* A row of its own below; on very wide screens a third column, which then also holds the evidence. */}
        <div className="grid min-w-0 gap-8 xl:col-span-12 xl:grid-cols-2 3xl:col-span-3 3xl:content-start 3xl:grid-cols-1 3xl:border-l 3xl:border-border-subtle 3xl:pl-8">
          <Panel title={C('howCalculated')} className="hidden 3xl:block">{evidence}</Panel>
          <Uncertainties run={run} state={runState} period={period} />
          {permissions.includes('review') && <LatestActivity />}
        </div>
      </div>
      {evidenceOpen && <EvidenceDrawer title={C('howCalculated')} subtitle={period?.name} onClose={() => setEvidenceOpen(false)}>{evidence}</EvidenceDrawer>}
    </div>
  );
}
