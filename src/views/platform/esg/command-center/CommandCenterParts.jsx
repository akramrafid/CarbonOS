'use client';

// The parts of the Command Center. Values arrive as the service sent them (commandCenterModel.js); these components
// change kilograms to tonnes and say in words what is missing. Nothing missing is shown as zero.
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { formatMoment, tonnes } from '../../../../lib/format';
import { sectionHref } from '../../../../config/workspaceSections';
import { Loading, Panel, auditText, personName, useEsgData } from '../ui';
import { MetricValue } from '../../../../components/ui/Metric';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { ErrorState, LoadingState } from '../../../../components/ui/States';
import { Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { ScopeChart, SCOPE_META } from '../../../../components/ui/charts/ScopeChart';
import { RangeChart } from '../../../../components/ui/charts/RangeChart';
import { ProgressSegments } from '../../../../components/ui/charts/ProgressSegments';
import { UncertaintyNote, describeUncertainty } from '../reports/AccountingBlocks';
import { ORGANISATION_ROW, facilityRows, factorsUsed, periodRows, uncertaintyRows } from './commandCenterModel';
import { CategoryMap } from '../scope3/CategoryMap';

const useCc = () => { const { t } = useTranslation(); return (key, options) => t(`workspace.cc.${key}`, options); };
const useScopes = () => { const C = useCc(); return ['scope1', 'scope2', 'scope3'].map((id) => ({ id, label: C(`scopeShort.${id}`) })); };
const short = (kg) => tonnes(kg, 1);
const runLabel = (run) => String(run.id).slice(0, 8);

/** Says that a part is loading or could not be read. Neither is the same as "nothing recorded". */
function Waiting({ state, rows = 4 }) {
  const C = useCc();
  return state === 'failed' ? <ErrorState message={C('notLoaded')} /> : <LoadingState rows={rows} />;
}

export function TextLink({ href, children }) {
  return <Link href={href} className="inline-flex min-h-[44px] items-center text-ui font-semibold text-accent underline-offset-4 hover:underline sm:min-h-0">{children}</Link>;
}

/** The dark canvas: one total, how sure it is, and every period side by side. */
export function Inventory({ run, state, periods, runs, period, isDemo }) {
  const { t } = useTranslation();
  const C = useCc();
  const scopes = useScopes();
  const total = run ? short(run.total_location_based_kg) : null;
  const unc = run?.combined_uncertainty;
  const rows = periodRows(periods, runs.runs).map((r) => ({
    ...r, note: [t(`workspace.status.${r.status}`, r.status), r.id === period?.id ? C('selectedPeriod') : null].filter(Boolean).join(' · '),
    none: r.id in runs.runs ? undefined : C('notRead'), // a failed request is not a missing record
  }));
  return (
    <section data-theme="dark" aria-label={C('inventoryTitle')} className="min-w-0 rounded-surface border border-border-subtle bg-bg-surface p-5 text-fg-primary sm:p-7">
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
        <h2 className="font-sans text-ui font-medium tracking-normal text-fg-secondary">{C('totalLabel')}{period && `: ${period.name}`}</h2>
        <StatusChip tone={isDemo ? 'waiting' : 'success'}>{C(isDemo ? 'provDemo' : 'provCalculated')}</StatusChip>
      </div>
      <div className="mt-2 min-h-[8.5rem]">
        <MetricValue data-cc-total={state} size="hero" value={total} unit={C('totalUnit')}
          missing={state === 'failed' ? C('totalNotShown') : state === 'loading' ? C('loading') : run ? C('notCalculated') : C('noRunYet')} />
        <p className="mt-2 max-w-prose text-ui text-fg-secondary">{C('totalBasis')}</p>
        {/* While loading, the sentence about the range already has its room, unseen. */}
        {state === 'loading' && <p aria-hidden="true" className="invisible mt-1 max-w-prose text-ui">{C('rangeUnknown', { count: 1 })}</p>}
        {run && total !== null && (
          <p className="mt-1 max-w-prose text-ui text-fg-primary" data-cc-range={unc?.status || 'none'}>
            {unc?.uncertainty_pct != null ? C('rangeKnown', { pct: Number(unc.uncertainty_pct) }) : unc?.unknown_sources?.length ? C('rangeUnknown', { count: unc.unknown_sources.length }) : null}
          </p>
        )}
        <p className="mt-1 text-ui text-fg-muted">{C('notAssured')}</p>
      </div>
      <div className="mt-6 border-t border-border-subtle pt-5">
        {runs.loading ? <LoadingState rows={2} /> : (
          <ScopeChart title={C('periodsTitle')} unit={C('totalUnit')} rowLabel={C('period')} barLabel={C('barLabel')} totalLabel={C('total')} scopes={scopes} rows={rows}
            format={short} none={C('noRecord')} source={`${C('basis')} ${C('sourceEach')} ${C('periodsNote')}`} synthetic={isDemo && C('synthetic')} />
        )}
      </div>
    </section>
  );
}

/** The Command Center before the session: the same canvas, saying what the total will contain, without a figure. */
export function Opening({ isDemo }) {
  return <div className="pt-[8.5rem] sm:pt-20"><Inventory run={null} state="loading" periods={[]} runs={{ runs: {}, loading: true }} period={null} isDemo={isDemo} /></div>;
}

const QUEUE_ORDER = { issue: 'danger', action: 'waiting', neutral: 'neutral' };

export function WorkQueue({ items, permissions }) {
  const C = useCc();
  return (
    <Panel title={C('queueTitle')} description={C('queueDescription')}>
      <ul className="divide-y divide-border-subtle border-y border-border-subtle">
        {items.map((item) => (
          <li key={item.id}>
            <Link href={item.href} data-queue={item.id} className="flex min-h-[44px] items-center gap-3 py-2 hover:bg-bg-elevated">
              <span className="min-w-0 flex-1">
                <StatusChip tone={item.count > 0 ? QUEUE_ORDER[item.tone] : 'neutral'} className="!whitespace-normal">{C(`queue.${item.id}`)}</StatusChip>
                {item.requires && !permissions.includes(item.requires) && <span className="block pl-4 text-caption text-fg-muted">{C('viewOnly')}</span>}
              </span>
              <span className={`text-h3 font-bold tabular-nums ${item.count > 0 ? 'text-fg-primary' : 'text-fg-muted'}`}>{item.count ?? '—'}</span>
            </Link>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

const READY_TONE = { done: 'success', todo: 'neutral', blocked: 'danger', unknown: 'neutral' };

export function Readiness({ items }) {
  const C = useCc();
  return (
    <Panel title={C('readinessTitle')} description={C('readinessDescription')}>
      <ol className="divide-y divide-border-subtle border-y border-border-subtle">
        {items.map((item) => (
          <li key={item.id}>
            <Link href={item.href} data-readiness={item.id} data-state={item.state} className="flex min-h-[44px] items-center justify-between gap-3 py-2 hover:bg-bg-elevated">
              <span className="min-w-0 text-ui text-fg-primary">{C(`ready.${item.id}`)}
                {item.detail && <span className="block text-caption text-fg-muted">{C('disclosureDetail', item.detail)}</span>}
              </span>
              <StatusChip tone={READY_TONE[item.state]}>{C(`state.${item.state}`)}</StatusChip>
            </Link>
          </li>
        ))}
      </ol>
    </Panel>
  );
}

/** Records by state. Only approved ones are part of a calculation, so this says how much of the ledger the total covers. */
export function Records({ counts, evidence, capped, failed }) {
  const { t } = useTranslation();
  const C = useCc();
  const segment = (id, tone) => ({ id, tone, label: t(`workspace.status.${id}`), count: counts[id] });
  return (
    <Panel title={C('recordsTitle')} description={C('recordsNote')} actions={<TextLink href={sectionHref('evidence')}>{C('openEvidence')}</TextLink>}>
      {!counts ? <Waiting state={failed ? 'failed' : 'loading'} rows={2} /> : counts.total === 0 ? <p className="text-ui text-fg-secondary">{C('noActivities')}</p> : (
        <>
          <ProgressSegments title={`${counts.total} ${C('recordsUnit')}`} segments={[segment('APPROVED', 'success'), segment('SUBMITTED', 'waiting'), segment('DRAFT', 'neutral'), segment('REJECTED', 'danger')]} />
          {evidence && <p className="text-ui text-fg-secondary">{capped ? C('evidenceCapped') : C('evidenceLine', { with: evidence.withReference, total: evidence.total })}</p>}
        </>
      )}
    </Panel>
  );
}

export function Facilities({ run, state, facilities, period }) {
  const C = useCc();
  const scopes = useScopes();
  const rows = facilityRows(facilities, run).map((r) => ({ ...r, label: r.id === ORGANISATION_ROW ? C('organisationRow') : r.label }));
  return (
    <Panel title={C('facilitiesTitle')} description={C('facilitiesNote')}>
      {state !== 'ready' ? <Waiting state={state} /> : !run ? <p className="text-ui text-fg-secondary">{C('noRunFacilities')}</p> : (
        <ScopeChart title={C('scopesTitle')} unit={C('totalUnit')} period={period?.name} rowLabel={C('facility')} barLabel={C('barLabel')} scopes={scopes} rows={rows} format={short} none={C('noRecord')}
          source={`${C('basis')} ${C('source', { run: runLabel(run), method: run.methodology_version })}`} />
      )}
    </Panel>
  );
}

export function Uncertainties({ run, state, period }) {
  const { t } = useTranslation();
  const C = useCc();
  const label = { scope1: C('scope1'), scope2: C('scope2Location'), scope3: C('scope3Approved'), total: C('total') };
  return (
    <Panel title={C('rangesTitle')} description={C('rangesDescription')}>
      {state !== 'ready' ? <Waiting state={state} /> : !run ? <p className="text-ui text-fg-secondary">{C('noRunYet')}</p> : (
        <>
          <RangeChart title={C('rangesTitle')} unit={C('totalUnit')} period={period?.name} source={C('source', { run: runLabel(run), method: run.methodology_version })}
            format={short} rows={uncertaintyRows(run).map((r) => {
              const { main, detail } = describeUncertainty(r.uncertainty, t);
              return { ...r, label: label[r.id], fill: SCOPE_META[r.id]?.fill || 'bg-fg-primary', text: r.value === null ? C('noRecord') : main, detail };
            })} />
          <UncertaintyNote uncertainty={run.uncertainty} />
        </>
      )}
    </Panel>
  );
}

export function Scope3Availability({ run, state }) {
  const C = useCc();
  const { t } = useTranslation();
  const categories = run?.scope3?.categories;
  return (
    <Panel title={C('scope3Title')} actions={<TextLink href={sectionHref('supply-chain')}>{C('scope3Open')}</TextLink>}>
      {state !== 'ready' ? <Waiting state={state} rows={3} /> : !categories ? <p className="text-ui text-fg-secondary">{t(run ? 'workspace.s3.oldRun' : 'workspace.cc.noRunYet')}</p> : <CategoryMap categories={categories} />}
    </Panel>
  );
}

/** Who did what last. The full record is the Audit Trail; it needs the review permission. */
export function LatestActivity() {
  const { t, i18n } = useTranslation();
  const C = useCc();
  const events = useEsgData('/api/esg/audit-events?limit=6');
  const when = (at) => new Intl.DateTimeFormat(i18n.language === 'bn' ? 'bn-BD-u-nu-latn' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(`${at}Z`));
  return (
    <Panel title={C('activityTitle')} actions={<TextLink href={sectionHref('audit')}>{C('activityOpen')}</TextLink>}>
      <Loading state={events} empty={C('activityNone')}>
        <ol className="grid gap-x-8 sm:grid-cols-2 xl:grid-cols-1">
          {(events.data?.items || []).map((e) => (
            <li key={e.id} className="border-t border-border-subtle py-2 text-ui">
              <span className="font-medium text-fg-primary">{auditText(e.action, t)}</span>
              <span className="block text-caption text-fg-muted">{personName(e.actor_sub, t)} · {when(e.created_at)}</span>
            </li>
          ))}
        </ol>
      </Loading>
    </Panel>
  );
}

/** Everything needed to repeat the calculation: method, inputs, who ran it, which factors. */
export function RunEvidence({ run, state, period, isDemo }) {
  const { t, i18n } = useTranslation();
  const C = useCc();
  if (state !== 'ready') return <Waiting state={state} />;
  if (!run) return <p className="text-ui text-fg-secondary">{C('noRunYet')}</p>;
  return (
    <div className="space-y-5" data-run-evidence={run.id}>
      <FactList>
        <Fact label={C('dataset')}>{C(isDemo ? 'datasetDemo' : 'datasetLive')}</Fact>
        <Fact label={C('period')}>{period?.name}</Fact>
        <Fact label={C('method')}><span className="font-mono text-caption">{run.methodology_version}</span></Fact>
        <Fact label={C('gwp')}>{run.gwp_basis}</Fact>
        <Fact label={C('calculatedBy')}>{personName(run.created_by, t)}</Fact>
        <Fact label={C('calculatedAt')}>{formatMoment(run.created_at, i18n.language)}</Fact>
        <Fact label={C('run')} wide><span className="font-mono text-caption">{run.id}</span></Fact>
        <Fact label={C('inputs')} wide><span className="break-all font-mono text-caption">SHA-256 {run.input_sha256}</span></Fact>
        <Fact label={C('factorsTitle')} wide>{C('factorsLine', { count: factorsUsed(run) })} <TextLink href={sectionHref('factors')}>{C('factorsOpen')}</TextLink></Fact>
        <Fact label={C('assurance')} wide>{C('notAssured')}</Fact>
      </FactList>
      <p className="text-ui text-fg-secondary">{C('exportsNote')} <TextLink href={sectionHref('periods')}>{C('openPeriods')}</TextLink></p>
    </div>
  );
}
