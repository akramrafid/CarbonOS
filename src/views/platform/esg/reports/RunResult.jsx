'use client';

// One calculation: its totals with their uncertainty, what must be fixed, and what lies behind the totals. Every figure
// is the accounting service's own; the browser converts kilograms to tonnes and adds nothing up.
import { useTranslation } from 'react-i18next';
import { MetricValue } from '../../../../components/ui/Metric';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { formatMoment, tonnes } from '../../../../lib/format';
import { Panel, Table, formatQuantity, formatTonnes, personName } from '../ui';
import { BaseYearState, EnergyBalance, Scope3Categories, Uncertainty, UncertaintyNote } from './AccountingBlocks';

function Total({ id, label, kg, note, unc }) {
  const { t } = useTranslation();
  return (
    <MetricValue label={label} value={tonnes(kg)} unit="tCO₂e" missing={t('workspace.reports.notReported')} size="lead" data-run-total={id} className="border-t border-border-strong pt-3"
      note={<>
        {unc && tonnes(kg) !== null && (
          <div className="text-caption">{t('workspace.unc.label')}: <Uncertainty value={unc} />
            {unc.interval && <span className="block">{t('workspace.unc.interval', { low: formatTonnes(unc.interval.low_kg), high: formatTonnes(unc.interval.high_kg) })}</span>}</div>
        )}
        {note && <p className="text-caption">{note}</p>}
      </>} />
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

export function RunTotals({ run, period }) {
  const { t, i18n } = useTranslation();
  const R = (key, options) => t(`workspace.reports.${key}`, options);
  const fallback = (run.exceptions || []).some((x) => x.code === 'MARKET_FALLBACK_GRID_AVERAGE');
  return (
    <div className="space-y-5" data-calculation-run={run.id}>
      <div className="grid gap-x-6 gap-y-5 sm:grid-cols-2 xl:grid-cols-4">
        <Total id="scope1" label={R('scope1')} kg={run.scope1_kg} unc={run.uncertainty?.scope1} />
        <Total id="scope2-location" label={R('scope2Location')} kg={run.scope2_location_kg} unc={run.uncertainty?.scope2_location} />
        <Total id="scope2-market" label={R('scope2Market')} kg={run.scope2_market_kg} unc={run.uncertainty?.scope2_market}
          note={run.scope2_market_kg == null ? R('marketMissing') : fallback ? R('marketFallback') : null} />
        <Total id="scope3" label={R('scope3')} kg={run.scope3?.total_kg ?? null} unc={run.scope3?.uncertainty}
          note={!run.scope3 ? t('workspace.s3.oldRun') : run.scope3.total_kg == null ? R('scope3None') : R('scope3Partial')} />
      </div>
      <div className="max-w-prose space-y-1 text-caption text-fg-secondary"><UncertaintyNote uncertainty={run.uncertainty} />
        <p>{R('prepared', { who: personName(run.created_by, t), when: formatMoment(run.created_at, i18n.language) })}{run.period_revision !== period?.revision ? ` (${R('earlier')})` : ''}</p>
        <p>{R('boundary')}: {R(run.boundary_method)}. {R('method')}: {run.methodology_version}, GWP {run.gwp_basis || '—'}. {R('inputs')}: <span className="font-mono">{(run.input_sha256 || '').slice(0, 12)}…</span></p>
      </div>
    </div>
  );
}

export function RunNotes({ run, facilityName }) {
  const { t } = useTranslation();
  const R = (key, options) => t(`workspace.reports.${key}`, options);
  if (!run.exceptions?.length) return null;
  return (
    <Panel title={R('notes')}>
      <ul className="divide-y divide-border-subtle border-y border-border-subtle">
        {groupExceptions(run.exceptions).map((x) => (
          <li key={x.key} data-exception={x.code} className="py-3 text-ui text-fg-primary">
            {x.blocking && <StatusChip tone="danger" className="mr-2">{R('blocks')}.</StatusChip>}
            {t(`workspace.exception.${x.code}`, x.detail || x.code)}
            <span className="mt-0.5 block text-caption text-fg-secondary">{[x.activity_type && t(`workspace.activity.${x.activity_type}`, x.activity_type), R('noteCount', { count: x.count }), [...x.facilities].map((id) => facilityName[id]).filter(Boolean).join(', '), x.code].filter(Boolean).join(' · ')}</span>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

export function RunDetails({ run, facilityName }) {
  const { t } = useTranslation();
  const R = (key, options) => t(`workspace.reports.${key}`, options);
  const lines = run.lines || [];
  return (
    <>
      <Panel title={t('workspace.energy.title')}><EnergyBalance energy={run.energy} facilityName={facilityName} /></Panel>
      <Panel title={t('workspace.s3.title')}><Scope3Categories scope3={run.scope3} /></Panel>
      <Panel title={t('workspace.baseYear.title')}><BaseYearState value={run.base_year} /></Panel>
      <Panel title={R('lines')}>
        {run.memo && Object.keys(run.memo).length > 0 && <p className="text-ui text-fg-secondary">{R('memo')}: {Object.entries(run.memo).map(([k, v]) => `${t(`workspace.activity.${k}`, k)} ${formatQuantity(v)} ${k.includes('kg') ? 'kg' : 'kWh'}`).join(', ')}</p>}
        {(run.excluded || []).length > 0 && <p className="text-ui text-fg-secondary">{R('excluded')}: {run.excluded.map((x) => facilityName[x.facility_id]).join(', ')}</p>}
        <details>
          <summary className="min-h-6 cursor-pointer py-1 text-ui font-medium text-accent">{R('linesOpen', { count: lines.length })}</summary>
          <div className="mt-3">
            <Table tall caption={R('lines')} rows={lines} columns={[
              { key: 'facility_id', label: t('workspace.common.facility'), render: (l) => facilityName[l.facility_id] },
              { key: 'scope', label: 'Scope', render: (l) => `${l.scope} (${l.method})` },
              { key: 'formula', label: R('formula'), render: (l) => <span className="font-mono text-caption">{l.formula}</span> },
              { key: 'factor_version', label: R('factor'), render: (l) => (l.factor_version != null ? `v${l.factor_version}` : l.factor_ref || '—') },
            ]} />
          </div>
        </details>
      </Panel>
    </>
  );
}
