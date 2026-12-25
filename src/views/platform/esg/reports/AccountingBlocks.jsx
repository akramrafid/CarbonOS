'use client';

// What a calculation says beyond its totals: uncertainty, energy balance, Scope 3 by category, base year.
// Every figure is the accounting service's own. The browser converts kWh to MWh and kg to tonnes and adds nothing up.
import { useTranslation } from 'react-i18next';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { CATEGORIES_BN, serviceName } from '../../../../content/workspace/serviceNames';
import { formatMonths } from '../../../../lib/format';
import { StatusBadge, Table, formatQuantity, formatTonnes } from '../ui';

const mwh = (kwh) => formatQuantity(Number(kwh) / 1000);

/** One uncertainty as {main, detail}. `status` exists since methodology 1.5; older results have only a percentage. */
export function describeUncertainty(unc, t) {
  if (!unc) return { main: '—' };
  if (unc.status === 'NOT_APPLICABLE') return { main: t('workspace.unc.none') };
  if (unc.status === 'UNKNOWN' || unc.uncertainty_pct === null || unc.uncertainty_pct === undefined) {
    const count = unc.unknown_sources?.length ?? unc.unknown_source_count;
    const known = Number(unc.known_sources_pct) > 0;
    return { main: t('workspace.unc.unknown'), unknown: true, detail: known && count ? t('workspace.unc.unknownDetail', { count, pct: unc.known_sources_pct }) : t('workspace.unc.unknownAll') };
  }
  return { main: t('workspace.unc.known', { pct: Number(unc.uncertainty_pct) }) };
}

/** The service words the detail of a note in English. The common one, months without a meter reading, is shown in the
 *  language of the page; any other stays as it came, marked as English. */
function IssueDetail({ detail }) {
  const { t, i18n } = useTranslation();
  const [, meter, gaps] = String(detail).match(/^Meter (.+): no record for (.+)$/) || [];
  if (!gaps || meter === 'not named') return <span lang="en">{detail}</span>;
  return t('workspace.energy.gap', { meter, dates: gaps.split(', ').map((gap) => formatMonths(...gap.split(' to '), i18n.language)).join(', ') });
}

export function Uncertainty({ value }) {
  const { t } = useTranslation();
  const { main, detail, unknown } = describeUncertainty(value, t);
  return (
    <span data-uncertainty={unknown ? 'unknown' : 'stated'}>
      <span className={unknown ? 'font-medium text-fg-primary' : 'tabular-nums'}>{main}</span>
      {detail && <span className="block text-caption text-fg-secondary">{detail}</span>}
    </span>
  );
}

/** Reports of methodology 1.4 and earlier are never recalculated, so their ranges stay too narrow. Say so there only. */
export function UncertaintyNote({ uncertainty }) {
  const { t } = useTranslation();
  return <p className="text-caption text-fg-secondary">{t(uncertainty && !uncertainty.model ? 'workspace.unc.oldMethod' : 'workspace.unc.note')}</p>;
}

const Tag = ({ group, status }) => {
  const { t } = useTranslation();
  const tone = ['COMPLETE', 'NO_CHANGES', 'BELOW_THRESHOLD'].includes(status) ? 'success' : ['INCONSISTENT', 'RECALCULATION_REQUIRED'].includes(status) ? 'danger' : 'waiting';
  return <StatusChip tone={tone} data-state={status}>{t(`workspace.${group}.${status}`)}</StatusChip>;
};

/** A flow without a record is not zero. Results from before the service listed its recorded flows show the figure. */
const isRecorded = ({ electricity_recorded: found }, key) => !found || (key === 'used_kwh' ? found.length > 0 : found.includes(key));

const FLOWS = [['purchased_kwh', '+'], ['onsite_renewable_kwh', '+'], ['captive_output_kwh', '+'], ['export_kwh', '−'], ['used_kwh', '=']];

export function EnergyBalance({ energy, facilityName = {} }) {
  const { t } = useTranslation();
  const E = (key, options) => t(`workspace.energy.${key}`, options);
  if (!energy) return <p className="text-ui text-fg-secondary">{E('notInRun')}</p>;
  if (energy.status === 'NO_DATA') return <p className="text-ui text-fg-secondary">{E('none')}</p>;
  // Reports locked before methodology 1.5 hold a smaller energy block without the electricity balance.
  if (!energy.electricity) return <p className="text-ui text-fg-primary">{E('total')}: {formatQuantity(energy.total_energy_mwh)} MWh</p>;
  const k = energy.electricity;
  const flow = (from, key) => (isRecorded(from, key) ? mwh(from.electricity[key]) : <span className="font-normal text-fg-secondary">{E('noRecord')}</span>);
  const longest = Math.max(...FLOWS.map(([key]) => Number(k[key]) || 0)); // bars are drawn against the largest flow
  const sites = energy.by_facility || [];
  const attributes = (energy.attributes || []).map((a) => `${a.ref || a.type} ${formatQuantity(a.mwh)}`).join(' + ');
  return (
    <div className="space-y-3" data-energy-balance={energy.status}>
      <p className="flex flex-wrap items-center gap-2 text-ui text-fg-secondary"><Tag group="energy" status={energy.status} /> {E('description')} {E('records', { count: energy.records?.length || 0 })}.</p>
      <Table caption={E('title')} rowKey="key" rows={FLOWS.map(([key, sign]) => ({ key, sign }))} columns={[
        { key: 'item', label: E('line'), render: (r) => <span className={r.key === 'used_kwh' ? 'font-semibold' : ''}><span aria-hidden="true" className="inline-block w-5 font-mono">{r.sign}</span>{E(r.key)}</span> },
        { key: 'bar', label: t('workspace.periodPage.bar'), hideLabel: true, render: (r) => (
          <span aria-hidden="true" className="block h-3 w-full min-w-[6rem] max-w-xs max-sm:hidden sm:w-48">
            {isRecorded(energy, r.key) && <span className={`block h-full rounded-r-sm ${r.key === 'used_kwh' ? 'bg-fg-primary' : r.key === 'export_kwh' ? 'border border-dashed border-border-strong' : 'bg-scope-2'}`} style={{ width: `${longest > 0 ? (Number(k[r.key]) / longest) * 100 : 0}%` }} />}
          </span>) },
        { key: 'mwh', label: E('mwh'), align: 'right', render: (r) => <span data-energy={r.key} className={`tabular-nums ${r.key === 'used_kwh' ? 'font-semibold' : ''}`}>{flow(energy, r.key)}</span> },
        ...(sites.length > 1 ? sites.map((f) => ({ key: f.facility_id, align: 'right', label: facilityName[f.facility_id] || f.facility_id.slice(0, 8), render: (r) => <span className="tabular-nums">{flow(f, r.key)}</span> })) : []),
      ]} />
      {(Number(k.storage_charge_kwh) > 0 || Number(k.storage_discharge_kwh) > 0) && <p className="text-ui text-fg-secondary">{E('storage', { charge: mwh(k.storage_charge_kwh), discharge: mwh(k.storage_discharge_kwh) })}</p>}
      <p className="text-ui text-fg-primary">{E('total')}: {energy.total_energy_mwh === null ? E('totalUnknown') : <span className="font-semibold tabular-nums">{formatQuantity(energy.total_energy_mwh)} MWh</span>}</p>
      {attributes && <p className="text-ui text-fg-secondary">{E('attributes', { mwh: attributes })}</p>}
      {energy.generators?.length > 0 && (
        <Table caption={E('generators')} rowKey="key" rows={energy.generators.map((g) => ({ ...g, key: `${g.facility_id}-${g.generator_ref}` }))} columns={[
          { key: 'generator_ref', label: E('generator') },
          { key: 'fuel_gj', align: 'right', label: E('fuel'), render: (g) => (g.fuel_gj === null ? E('notMeasured') : formatQuantity(g.fuel_gj)) },
          { key: 'output_kwh', align: 'right', label: E('output'), render: (g) => mwh(g.output_kwh) },
          { key: 'conversion_loss_gj', align: 'right', label: E('loss'), render: (g) => (g.conversion_loss_gj === null ? E('notMeasured') : formatQuantity(g.conversion_loss_gj)) },
          { key: 'efficiency_pct', align: 'right', label: E('efficiency'), render: (g) => (g.efficiency_pct === null ? E('notMeasured') : `${formatQuantity(g.efficiency_pct)}%`) },
        ]} />
      )}
      {energy.issues?.length > 0 && (
        <details open={energy.status === 'INCONSISTENT'}>
          <summary className="cursor-pointer py-1 text-ui font-medium text-fg-primary">{E('issues')} ({energy.issues.length})</summary>
          <ul className="space-y-1 text-ui text-fg-primary">
            {energy.issues.map((x, i) => (
              <li key={i} data-energy-issue={x.code}>{t(`workspace.exception.${x.code}`, x.code)}
                <span className="block text-caption text-fg-secondary">{[facilityName[x.facility_id], t(`workspace.activity.${x.activity_type}`, x.activity_type)].filter(Boolean).join(' · ')} · <IssueDetail detail={x.detail} /></span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

/** `listEmpty`: false where a map of all fifteen categories already names the ones without a record. */
export function Scope3Categories({ scope3, listEmpty = true }) {
  const { t, i18n } = useTranslation();
  const name = (c) => serviceName(CATEGORIES_BN, c.category, c.title, i18n.language);
  const S = (key, options) => t(`workspace.s3.${key}`, options);
  if (!scope3?.categories) return <p className="text-ui text-fg-secondary">{S('oldRun')}</p>;
  const gaps = scope3.category3?.gaps || [];
  const used = scope3.categories.filter((c) => c.status !== 'NOT_RECORDED');
  const empty = scope3.categories.filter((c) => c.status === 'NOT_RECORDED');
  return (
    <div className="space-y-3" data-scope3-status={scope3.status}>
      <p className="text-ui text-fg-primary">{S('total')}: <span className="font-semibold tabular-nums">{scope3.total_kg === null ? S('totalNone') : formatTonnes(scope3.total_kg)}</span>
        {scope3.supplier_specific_share_pct != null && <span className="text-fg-secondary"> · {S('primary', { pct: Number(scope3.supplier_specific_share_pct) })}</span>}</p>
      {used.length > 0 && <Table caption={S('title')} rowKey="category" rows={used} columns={[
        { key: 'title', label: S('category'), render: name },
        { key: 'status', label: S('status'), render: (c) => <StatusBadge status={c.status} /> },
        { key: 'emissions_kg', label: S('emissions'), align: 'right', render: (c) => <span className="whitespace-nowrap tabular-nums">{c.emissions_kg === null ? '—' : formatTonnes(c.emissions_kg)}</span> },
        { key: 'uncertainty', label: t('workspace.report.uncertainty'), render: (c) => (c.uncertainty ? <Uncertainty value={c.uncertainty} /> : '—') },
        ...['approved', 'pending', 'excluded'].map((key) => ({ key, label: S(key), align: 'right' })),
      ]} />}
      {listEmpty && empty.length > 0 && <p className="text-ui text-fg-secondary" data-scope3-empty={empty.length}><span className="font-medium text-fg-primary">{t('workspace.status.NOT_RECORDED')} ({empty.length}):</span> {empty.map(name).join('; ')}. {S('notZero')}</p>}
      <p className="text-caption text-fg-secondary">{scope3.category3?.derived ? S('derived') : ''}</p>
      {gaps.length > 0 && (
        <details>
          <summary className="cursor-pointer py-1 text-ui font-medium text-fg-primary">{S('gaps')} ({gaps.length})</summary>
          <p className="text-ui text-fg-secondary">{S('gapsHelp')}</p>
          <ul className="list-disc space-y-1 pl-5 text-ui text-fg-primary">
            {gaps.map((g) => <li key={g.activity_type + g.factor_kind}>{S('gapLine', { activity: t(`workspace.activity.${g.activity_type}`), quantity: formatQuantity(g.quantity), unit: g.unit, kind: S(`kinds.${g.factor_kind}`) })}</li>)}
          </ul>
        </details>
      )}
      {scope3.outside_boundary?.length > 0 && <p className="text-ui text-fg-secondary">{S('outside')}: {scope3.outside_boundary.length}</p>}
    </div>
  );
}

/** The base-year block of a calculation or a locked report, and the answer of GET /base-year-policy/assessment. */
export function BaseYearState({ value }) {
  const { t } = useTranslation();
  const B = (key, options) => t(`workspace.baseYear.${key}`, options);
  if (!value) return null;
  const open = value.ownership_changes_not_assessed?.length || 0;
  return (
    <div className="space-y-1 text-ui text-fg-primary" data-base-year={value.status}>
      <p className="flex flex-wrap items-center gap-2"><Tag group="baseYear" status={value.status} />
        {value.policy && <span>{B('period')}: {value.policy.period}, {formatQuantity(value.base_year_tco2e)} tCO₂e ({B('version')} {value.policy.version})</span>}</p>
      <p className="text-fg-secondary">{B(`explain.${value.status}`)}</p>
      {value.policy && value.changes?.length > 0 && (
        <p>{value.cumulative_pct === null ? B('noRatio') : B('cumulative', { pct: Number(value.cumulative_pct), threshold: Number(value.threshold_pct) })}
          {value.net_pct != null && ` · ${B('net', { pct: Number(value.net_pct) })}`}</p>
      )}
      {value.changes?.length > 0 && value.recalculated_total_tco2e != null && <p>{B('after', { value: formatQuantity(value.recalculated_total_tco2e) })}</p>}
      {value.pending_changes > 0 && <p>{B('waiting', { count: value.pending_changes })}</p>}
      {open > 0 && <p>{B('openOwnership')}: {open}</p>}
    </div>
  );
}
