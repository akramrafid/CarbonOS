'use client';

// Presentational pieces of the Command Center. Values arrive already derived (commandCenterModel.js); these
// components only format them. Missing values render as "Not calculated" / "—", never as zero.
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { ScopeBreakdownBar, EmissionsTrendChart } from '../../../../components/ui/ClimateCharts';
import { formatTonnes } from '../overviewHelpers';
import { Button } from '../../../../components/ui/Button';
import { Uncertainty, UncertaintyNote } from '../reports/AccountingBlocks';
import { UNATTRIBUTED_FACILITY } from './commandCenterModel';

const tonnesText = (value, t) => (value === null || value === undefined ? t('workspace.cc.notCalculated', 'Not calculated') : `${formatTonnes(value)} tCO₂e`);

/** Says that a panel is loading or could not be read. Neither is the same as "nothing recorded". */
function Waiting({ state }) {
  const { t } = useTranslation();
  return <p role="status" className="text-sm text-fg-secondary">{state === 'failed' ? t('workspace.cc.notLoaded') : t('workspace.cc.loading')}</p>;
}

export function SectionCard({ title, description, action, children, className = '' }) {
  return (
    <section aria-label={title} className={`min-w-0 rounded-2xl border border-border-subtle bg-bg-surface p-5 sm:p-6 ${className}`}>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="text-base font-bold text-fg-primary">{title}</h2>
          {description && <p className="mt-1 max-w-prose text-xs text-fg-secondary">{description}</p>}
        </div>
        {action}
      </header>
      {children}
    </section>
  );
}

export function TextLink({ href, children }) {
  return (
    <Link href={href} className="inline-flex min-h-[44px] items-center text-xs font-semibold text-accent underline-offset-4 hover:underline focus-ring-standard rounded">
      {children}
    </Link>
  );
}

/** The inventory for the selected period: one total, its scope composition and each scope's value with uncertainty. */
export function InventoryHero({ inventory: loaded, period, state }) {
  const { t } = useTranslation();
  const ready = state === 'ready';
  const inventory = ready ? loaded : {};
  const scopes = [
    { id: 'scope1', label: t('workspace.cc.scope1', 'Scope 1'), value: inventory.scope1Tonnes ?? null, unc: inventory.uncertainty?.scope1 },
    { id: 'scope2_location', label: t('workspace.cc.scope2Location', 'Scope 2 (location-based)'), value: inventory.scope2LocationTonnes ?? null, unc: inventory.uncertainty?.scope2_location },
    { id: 'scope3', label: t('workspace.cc.scope3Approved', 'Scope 3 (approved records)'), value: inventory.scope3Tonnes ?? null, unc: inventory.uncertainty?.scope3 },
  ];
  return (
    <SectionCard
      title={t('workspace.cc.inventoryTitle', 'Gross inventory')}
      description={t('workspace.cc.inventoryDescription', 'Scope 1 and 2 from the latest calculation run over approved records; Scope 3 from approved value-chain records.')}
      className="lg:col-span-7"
    >
      <p className={`font-display font-bold tabular-nums text-fg-primary ${state === 'failed' ? 'text-xl' : 'text-4xl sm:text-5xl'}`} data-cc-total={state}>
        {state === 'failed' ? t('workspace.cc.totalNotShown') : !ready ? t('workspace.cc.loading', 'Loading…') : tonnesText(inventory.hasRun ? inventory.totalTonnes : null, t)}
      </p>
      <p className="mt-1 text-xs text-fg-secondary">
        {period?.name}{!ready || inventory.hasRun ? '' : ` · ${t('workspace.cc.noRunYet', 'no calculation run for this period yet')}`}
      </p>
      <div className="mt-5">
        <ScopeBreakdownBar title={t('workspace.cc.scopeMix', 'Composition by scope')} scopes={scopes.map(({ id, label, value }) => ({ id, label, value }))} pending={!ready} />
      </div>
      <table className="mt-4 w-full text-left text-sm">
        <caption className="sr-only">{t('workspace.cc.scopeTable', 'Emissions by scope')}</caption>
        <thead className="font-mono text-[11px] uppercase tracking-wider text-fg-muted">
          <tr>
            <th scope="col" className="py-1.5 pr-3">{t('workspace.cc.scope', 'Scope')}</th>
            <th scope="col" className="py-1.5 pr-3 text-right">tCO₂e</th>
            <th scope="col" className="py-1.5 text-right">{t('workspace.cc.uncertainty', 'Uncertainty (95%)')}</th>
          </tr>
        </thead>
        <tbody>
          {scopes.map((s) => (
            <tr key={s.id} className="border-t border-border-subtle">
              <th scope="row" className="py-2 pr-3 font-medium text-fg-primary">{s.label}</th>
              <td className="py-2 pr-3 text-right font-mono tabular-nums text-fg-primary">{s.value === null ? '—' : formatTonnes(s.value)}</td>
              <td className="py-2 text-right text-fg-secondary">{s.value === null ? '—' : <Uncertainty value={s.unc} />}</td>
            </tr>
          ))}
          <tr className="border-t border-border-subtle">
            <th scope="row" className="py-2 pr-3 font-medium text-fg-secondary">{t('workspace.cc.scope2Market', 'Scope 2 (market-based, memo)')}</th>
            <td className="py-2 pr-3 text-right font-mono tabular-nums text-fg-secondary">{inventory.scope2MarketTonnes == null ? '—' : formatTonnes(inventory.scope2MarketTonnes)}</td>
            <td className="py-2 text-right text-fg-secondary">{inventory.scope2MarketTonnes == null ? '—' : <Uncertainty value={inventory.uncertainty?.scope2_market} />}</td>
          </tr>
        </tbody>
      </table>
      <div className="mt-2"><UncertaintyNote uncertainty={inventory.uncertainty} /></div>
    </SectionCard>
  );
}

const STATE_META = {
  done: { mark: '✓', cls: 'text-accent', labelKey: 'workspace.cc.state.done', label: 'Done' },
  todo: { mark: '○', cls: 'text-fg-muted', labelKey: 'workspace.cc.state.todo', label: 'To do' },
  blocked: { mark: '!', cls: 'text-status-danger', labelKey: 'workspace.cc.state.blocked', label: 'Blocked' },
  unknown: { mark: '–', cls: 'text-fg-muted', labelKey: 'workspace.cc.state.unknown', label: 'Not known yet' },
};

const READINESS_TEXT = {
  activityApproved: ['workspace.cc.ready.activityApproved', 'All activity records reviewed'],
  calculated: ['workspace.cc.ready.calculated', 'Calculation run for this period'],
  noBlocking: ['workspace.cc.ready.noBlocking', 'No blocking calculation exceptions'],
  disclosure: ['workspace.cc.ready.disclosure', 'Disclosure requirements addressed'],
  locked: ['workspace.cc.ready.locked', 'Period locked by a second person'],
  snapshot: ['workspace.cc.ready.snapshot', 'Reproducible snapshot available for export'],
};

export function ReadinessChecklist({ items }) {
  const { t } = useTranslation();
  return (
    <SectionCard
      title={t('workspace.cc.readinessTitle', 'Reporting readiness')}
      description={t('workspace.cc.readinessDescription', 'What still stands between this period and a reportable inventory. Not a compliance determination.')}
      className="lg:col-span-5"
    >
      <ol className="space-y-1">
        {items.map((item) => {
          const meta = STATE_META[item.state];
          const [key, fallback] = READINESS_TEXT[item.id];
          return (
            <li key={item.id}>
              <Link href={item.href} className="flex min-h-[44px] items-center gap-3 rounded-lg px-2 py-1.5 hover:bg-bg-elevated focus-ring-standard" data-readiness={item.id} data-state={item.state}>
                <span aria-hidden="true" className={`w-4 text-center font-mono font-bold ${meta.cls}`}>{meta.mark}</span>
                <span className="flex-1 text-sm text-fg-primary">
                  {t(key, fallback)}
                  {item.detail && (
                    <span className="block text-xs text-fg-secondary">
                      {t('workspace.cc.disclosureDetail', { addressed: item.detail.addressed, total: item.detail.total, framework: item.detail.framework, defaultValue: `${item.detail.addressed} of ${item.detail.total} ${item.detail.framework} requirements addressed` })}
                    </span>
                  )}
                </span>
                <span className={`font-mono text-[11px] uppercase ${meta.cls}`}>{t(meta.labelKey, meta.label)}</span>
              </Link>
            </li>
          );
        })}
      </ol>
    </SectionCard>
  );
}

const QUEUE_TEXT = {
  review: ['workspace.cc.queue.review', 'Records waiting for review'],
  rejected: ['workspace.cc.queue.rejected', 'Rejected records to correct'],
  drafts: ['workspace.cc.queue.drafts', 'Drafts not yet submitted'],
  factorApprovals: ['workspace.cc.queue.factorApprovals', 'Emission factors awaiting approval'],
  missingFactors: ['workspace.cc.queue.missingFactors', 'Activities without an applicable factor'],
  blocking: ['workspace.cc.queue.blocking', 'Other blocking calculation exceptions'],
};

export function WorkQueue({ items, permissions }) {
  const { t } = useTranslation();
  return (
    <SectionCard
      title={t('workspace.cc.queueTitle', 'Needs attention')}
      description={t('workspace.cc.queueDescription', 'Counts for this period and facility filter. Open an item to act on it.')}
      className="lg:col-span-5"
    >
      <ul className="divide-y divide-border-subtle">
        {items.map((item) => {
          const [key, fallback] = QUEUE_TEXT[item.id];
          const canAct = !item.requires || permissions.includes(item.requires);
          const emphasis = item.count > 0 && item.tone !== 'neutral';
          return (
            <li key={item.id}>
              <Link href={item.href} className="flex min-h-[48px] items-center gap-3 px-1 py-2 hover:bg-bg-elevated focus-ring-standard rounded" data-queue={item.id}>
                <span className={`min-w-[2.5rem] text-right font-mono text-lg font-bold tabular-nums ${emphasis ? (item.tone === 'issue' ? 'text-status-danger' : 'text-fg-primary') : 'text-fg-muted'}`}>
                  {item.count ?? '—'}
                </span>
                <span className="flex-1 text-sm text-fg-primary">
                  {t(key, fallback)}
                  {!canAct && <span className="block text-xs text-fg-muted">{t('workspace.cc.viewOnly', 'View only for your role')}</span>}
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
    </SectionCard>
  );
}

export function TrendPanel({ series, state }) {
  const { t } = useTranslation();
  const known = series.filter((p) => p.value !== null).length;
  return (
    <SectionCard
      title={t('workspace.cc.trendTitle', 'Scope 1 + 2 by period')}
      description={t('workspace.cc.trendDescription', 'Location-based totals from each period’s latest calculation run. Gaps are periods without a run. No change between periods is shown: comparing years needs a recalculated base year.')}
      className="lg:col-span-7"
    >
      {state !== 'ready' ? (
        <Waiting state={state} />
      ) : known === 0 ? (
        <p className="rounded-lg border border-dashed border-border-subtle px-3 py-6 text-sm text-fg-secondary">
          {t('workspace.cc.noTrend', 'No period has a calculation run yet.')}
        </p>
      ) : (
        <>
          <EmissionsTrendChart title={t('workspace.cc.trendChart', 'Scope 1 + 2 (location-based)')} points={series} unit="tCO₂e" />
          <table className="sr-only">
            <caption>{t('workspace.cc.trendTable', 'Scope 1 + 2 by period')}</caption>
            <tbody>{series.map((p) => <tr key={p.periodId}><th scope="row">{p.label}</th><td>{p.value === null ? '—' : formatTonnes(p.value)}</td></tr>)}</tbody>
          </table>
        </>
      )}
    </SectionCard>
  );
}

export function FacilityContribution({ contribution, state, selectedFacility, onSelect }) {
  const { t } = useTranslation();
  const max = Math.max(0, ...contribution.rows.map((r) => r.total ?? 0));
  return (
    <SectionCard
      title={t('workspace.cc.facilityTitle', 'Facility contribution')}
      description={t('workspace.cc.facilityDescription', 'Scope 1 and Scope 2 (location-based) by facility in the latest run. Select a facility to filter the work queue and evidence coverage.')}
      className="lg:col-span-7"
    >
      {state !== 'ready' ? (
        <Waiting state={state} />
      ) : !contribution.hasRun ? (
        <p className="text-sm text-fg-secondary">{t('workspace.cc.noRunFacilities', 'Facility totals appear after a calculation run.')}</p>
      ) : (
        <table className="w-full text-left text-sm">
          <caption className="sr-only">{t('workspace.cc.facilityTitle', 'Facility contribution')}</caption>
          <thead className="font-mono text-[11px] uppercase tracking-wider text-fg-muted">
            <tr>
              <th scope="col" className="py-1.5 pr-3">{t('workspace.cc.facility', 'Facility')}</th>
              <th scope="col" className="py-1.5 pr-3 text-right">tCO₂e</th>
              <th scope="col" className="py-1.5 w-2/5"><span className="sr-only">{t('workspace.cc.share', 'Share')}</span></th>
            </tr>
          </thead>
          <tbody>
            {contribution.rows.map((row) => {
              const name = row.id === UNATTRIBUTED_FACILITY ? t('workspace.cc.unattributed', 'Not attributed to a facility') : row.name;
              const selected = selectedFacility === row.id;
              return (
                <tr key={row.id} className={`border-t border-border-subtle ${selected ? 'bg-accent/10' : ''}`}>
                  <th scope="row" className="py-2 pr-3 font-medium">
                    {row.id === UNATTRIBUTED_FACILITY ? (
                      <span className="text-fg-secondary">{name}</span>
                    ) : (
                      <Button variant="link" size="sm" onClick={() => onSelect(selected ? '' : row.id)} aria-pressed={selected}>
                        {name}
                      </Button>
                    )}
                  </th>
                  <td className="py-2 pr-3 text-right font-mono tabular-nums text-fg-primary">
                    {row.total === null ? <span className="text-fg-muted text-xs">{t('workspace.cc.noLines', 'No calculated lines')}</span> : formatTonnes(row.total)}
                  </td>
                  <td className="py-2" aria-hidden="true">
                    {row.total !== null && max > 0 && (
                      <div className="h-2 rounded-full bg-bg-muted"><div className="h-2 rounded-full bg-accent" style={{ width: `${(row.total / max) * 100}%` }} /></div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </SectionCard>
  );
}

export function EvidenceCoverage({ coverage, capped, state, href }) {
  const { t } = useTranslation();
  return (
    <SectionCard
      title={t('workspace.cc.evidenceTitle', 'Evidence references')}
      description={t('workspace.cc.evidenceDescription', 'Current activity records that point to a source document, page or excerpt. A reference shows where a value came from; it does not prove the value is correct.')}
      action={<TextLink href={href}>{t('workspace.cc.openEvidence', 'Open Evidence Vault')}</TextLink>}
      className="lg:col-span-5"
    >
      {state !== 'ready' ? (
        <Waiting state={state} />
      ) : capped ? (
        <p className="text-sm text-fg-secondary">{t('workspace.cc.evidenceCapped', 'More than 200 records in this view; open the Carbon Ledger to filter them.')}</p>
      ) : coverage.total === 0 ? (
        <p className="text-sm text-fg-secondary">{t('workspace.cc.noActivities', 'No activity records in this view yet.')}</p>
      ) : (
        <>
          <p className="font-mono text-2xl font-bold tabular-nums text-fg-primary">
            {coverage.withReference} <span className="text-base font-normal text-fg-secondary">/ {coverage.total}</span>
          </p>
          <div className="mt-3 h-2 rounded-full bg-bg-muted" role="img" aria-label={t('workspace.cc.evidenceBar', { with: coverage.withReference, total: coverage.total, defaultValue: `${coverage.withReference} of ${coverage.total} records have an evidence reference` })}>
            <div className="h-2 rounded-full bg-accent" style={{ width: `${(coverage.share ?? 0) * 100}%` }} />
          </div>
          <p className="mt-2 text-xs text-fg-secondary">
            {t('workspace.cc.withoutReference', { count: coverage.withoutReference, defaultValue: `${coverage.withoutReference} without a reference` })}
          </p>
        </>
      )}
    </SectionCard>
  );
}
