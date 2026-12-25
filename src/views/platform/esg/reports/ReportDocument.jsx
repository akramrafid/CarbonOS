'use client';

// One emissions report for reading and printing. A locked period shows the stored snapshot exactly as it was locked;
// an open period shows its latest calculation run and says that it can still change. The browser adds nothing up.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgGet } from '../../../../lib/esgApi';
import { formatDates } from '../../../../lib/format';
import { Button, Notice, Panel, Table, errorText, formatQuantity, formatTonnes, personName, useEsgData } from '../ui';
import { BaseYearState, EnergyBalance, Scope3Categories, Uncertainty, UncertaintyNote } from './AccountingBlocks';
import { billIdOf } from '../evidence/evidenceModel';
import LedgerRecordDrawer from '../ledger/LedgerRecordDrawer';

const tonnes = (kg) => (kg === null || kg === undefined ? null : Number(kg) / 1000);

/** An open period's run in the shape of a locked report. Unit conversion only. */
export function runAsReport(run, { org, period, facilities }) {
  return {
    organization: org,
    period,
    methodology_version: run.methodology_version,
    gwp_basis: run.gwp_basis,
    input_sha256: run.input_sha256,
    prepared_by: run.created_by,
    approved_by: null,
    totals_tco2e: {
      scope1: tonnes(run.scope1_kg), scope2_location_based: tonnes(run.scope2_location_kg), scope2_market_based: tonnes(run.scope2_market_kg),
      scope2_market_based_status: (run.exceptions || []).some((x) => x.code === 'MARKET_FALLBACK_GRID_AVERAGE') ? 'GRID_AVERAGE_FALLBACK' : null,
      scope3: tonnes(run.scope3?.total_kg),
    },
    uncertainty: run.uncertainty,
    scope3: run.scope3,
    energy_consumption: run.energy,
    base_year: run.base_year,
    by_facility: Object.entries(run.by_facility || {}).map(([id, v]) => ({
      facility_id: id, facility_name: facilities[id] || null,
      scope1_tco2e: tonnes(v.scope1_kg), scope2_location_tco2e: tonnes(v.scope2_location_kg),
    })),
    lines: run.lines || [],
    factors_used: null,
    disclaimers: [],
  };
}

/** Every ledger record of the period, by id: the evidence behind the report's lines. */
function usePeriodRecords(periodId) {
  const [state, setState] = useState({ records: null, error: null });
  useEffect(() => {
    let live = true;
    (async () => {
      const records = {};
      for (let offset = 0, total = 1; offset < total; offset += 200) {
        const page = await esgGet(`/api/esg/activities?period_id=${periodId}&limit=200&offset=${offset}`);
        total = page.total;
        page.items.forEach((r) => { records[r.id] = r; });
      }
      return records;
    })().then((records) => { if (live) setState({ records, error: null }); }, (e) => { if (live) setState({ records: null, error: errorText(e) }); });
    return () => { live = false; };
  }, [periodId]);
  return state;
}

export default function ReportDocument({ report, sha256, canReview, onClose }) {
  const { t, i18n } = useTranslation();
  const [record, setRecord] = useState(null);
  const evidence = usePeriodRecords(report.period.id);
  const coverage = useEsgData(`/api/esg/periods/${report.period.id}/coverage`);
  const approvedFactors = useEsgData(report.factors_used ? null : '/api/esg/factors?status=APPROVED&limit=200');
  const records = evidence.records || {};
  const facilityName = Object.fromEntries(report.by_facility.map((f) => [f.facility_id, f.facility_name || f.facility_id]));
  // One line per record: electricity also has a market-based line, whose total is stated above.
  const lines = report.lines.filter((l) => l.method !== 'market')
    .map((l) => ({ ...l, record: records[l.activity_id], key: `${l.activity_id}-${l.scope}-${l.method}` }))
    .sort((a, b) => `${facilityName[a.facility_id]}${a.record?.activity_type}${a.record?.activity_start}`.localeCompare(`${facilityName[b.facility_id]}${b.record?.activity_type}${b.record?.activity_start}`));
  const used = new Set(lines.map((l) => l.factor_id).filter(Boolean));
  const factors = report.factors_used || (approvedFactors.data?.items || []).filter((f) => used.has(f.id));
  const activityOf = (l) => (l.record ? t(`workspace.activity.${l.record.activity_type}`) : t('workspace.ledgerPage.scope', { scope: l.scope }));
  const gaps = (coverage.data?.series || []).map((s) => ({ ...s, months: s.months.filter((m) => !['approved', 'not_due'].includes(m.status)) })).filter((s) => s.months.length);
  const totals = report.totals_tco2e;
  const totalRows = [
    ['scope1', totals.scope1, report.uncertainty?.scope1], ['scope2Location', totals.scope2_location_based, report.uncertainty?.scope2_location],
    ['scope2Market', totals.scope2_market_based, report.uncertainty?.scope2_market],
    ['scope3', totals.scope3, report.scope3?.uncertainty || (report.scope3_uncertainty_pct ? { uncertainty_pct: report.scope3_uncertainty_pct } : null)],
  ].map(([id, value, unc]) => ({ id, value, unc: value === null || value === undefined ? null : unc }));
  const amount = (v) => (v === null || v === undefined ? t('workspace.reports.notReported') : formatTonnes(Number(v) * 1000));
  const heading = (key) => <h3 className="text-base font-semibold text-fg-primary">{t(`workspace.report.${key}`)}</h3>;

  return (
    <div data-report-document={sha256 ? 'locked' : 'open'}>
      <Panel title={`${t('workspace.report.title')}: ${report.organization.name}`} description={`${report.period.name}, ${formatDates(report.period.start_date, report.period.end_date, i18n.language)}`}
        actions={<div className="flex gap-2 print:hidden"><Button variant="secondary" onClick={() => window.print()}>{t('workspace.report.print')}</Button><Button variant="ghost" onClick={onClose}>{t('workspace.report.close')}</Button></div>}>
        <div className="space-y-1 border-l-2 border-status-warning py-1 pl-4 text-ui text-fg-primary">
          {report.organization.is_demo && <p className="font-semibold">{t('workspace.report.demo')}</p>}
          <p>{t('workspace.report.notAssured')}</p>
          {!sha256 && <p>{t('workspace.report.open')}</p>}
        </div>
        <Notice error={evidence.error || coverage.error || approvedFactors.error} />

        {heading('totals')}
        <Table caption={t('workspace.report.totals')} rows={totalRows} columns={[
          { key: 'id', label: t('workspace.report.measure'), render: (r) => t(`workspace.reports.${r.id}`) },
          { key: 'value', label: t('workspace.report.emissions'), align: 'right', render: (r) => <span className="font-semibold tabular-nums" data-report-total={r.id}>{amount(r.value)}</span> },
          { key: 'unc', label: t('workspace.report.uncertainty'), render: (r) => <Uncertainty value={r.unc} /> },
        ]} />
        <UncertaintyNote uncertainty={report.uncertainty} />

        {heading('byFacility')}
        <Table caption={t('workspace.report.byFacility')} rowKey="facility_id" rows={report.by_facility} columns={[
          { key: 'facility_name', label: t('workspace.common.facility'), render: (f) => f.facility_name || f.facility_id },
          // Reports locked before schema 3 call these fields _kg although they hold tonnes; they are never rewritten.
          { key: 'scope1', label: t('workspace.reports.scope1'), align: 'right', render: (f) => amount(f.scope1_tco2e ?? f.scope1_kg) },
          { key: 'scope2', label: t('workspace.reports.scope2Location'), align: 'right', render: (f) => amount(f.scope2_location_tco2e ?? f.scope2_location_kg) },
        ]} />

        {report.energy_consumption && <>{heading('energy')}<EnergyBalance energy={report.energy_consumption} facilityName={facilityName} /></>}
        {report.scope3?.categories && <>{heading('scope3')}<Scope3Categories scope3={report.scope3} /></>}
        {report.base_year && <>{heading('baseYear')}<BaseYearState value={report.base_year} /></>}

        {heading('missing')}
        {gaps.length === 0 ? <p className="text-ui text-fg-secondary">{coverage.data ? t('workspace.report.none') : t('workspace.common.loading')}</p> : (
          <ul className="space-y-1 text-ui text-fg-primary" data-report-gaps>
            {gaps.map((s) => (
              <li key={s.facility_id + s.activity_type}>{facilityName[s.facility_id] || s.facility_id}, {t(`workspace.activity.${s.activity_type}`)}: {s.months.map((m) => `${m.month} (${t(`workspace.coverage.${m.status}`)})`).join(', ')}</li>
            ))}
          </ul>
        )}

        {heading('factors')}
        <Table caption={t('workspace.report.factors')} rows={factors} columns={[
          { key: 'activity_type', label: t('workspace.report.source'), render: (f) => t(`workspace.activity.${f.activity_type}`, f.activity_type) },
          { key: 'kgco2e_per_unit', label: t('workspace.report.factorValue'), render: (f) => <span className="tabular-nums">{Number(f.kgco2e_per_unit)} kg CO₂e/{f.unit}, v{f.version}</span> },
          { key: 'source_publisher', label: t('workspace.report.document'), render: (f) => <span>{f.source_publisher}{f.source_document ? <span className="block text-caption text-fg-secondary">{f.source_document}</span> : null}</span> },
          { key: 'uncertainty_pct', label: t('workspace.report.uncertainty'), render: (f) => (f.uncertainty_pct != null ? `±${Number(f.uncertainty_pct)}%` : t('workspace.unc.unknown')) },
        ]} />

        {heading('linesByFacility')}
        <Table caption={t('workspace.report.linesByFacility')} rowKey="key" rows={lines} columns={[
          { key: 'facility_id', label: t('workspace.common.facility'), render: (l) => facilityName[l.facility_id] || l.facility_id },
          { key: 'activity', label: t('workspace.report.source'), render: activityOf },
          { key: 'dates', label: t('workspace.report.dates'), render: (l) => (l.record ? <span className="whitespace-nowrap">{formatDates(l.record.activity_start, l.record.activity_end, i18n.language)}</span> : '—') },
          { key: 'quantity', label: t('workspace.report.quantity'), align: 'right', render: (l) => <span className="whitespace-nowrap tabular-nums">{formatQuantity(l.quantity)} {l.unit}</span> },
          { key: 'emissions_kg', label: t('workspace.report.emissions'), align: 'right', render: (l) => <span className="whitespace-nowrap tabular-nums">{formatQuantity(l.emissions_kg)} kg CO₂e</span> },
          { key: 'evidence', label: t('workspace.report.evidence'), render: (l) => {
            if (!l.record) return '—';
            const text = billIdOf(l.record) ? t('workspace.report.fromBill') : l.record.source_ref || t('workspace.ledgerPage.noSource');
            const open = t('workspace.report.openRecord', { facility: facilityName[l.facility_id], activity: activityOf(l), from: l.record.activity_start });
            return <Button variant="link" size="sm" className="!justify-start text-left" onClick={() => setRecord(l.record)} aria-label={`${text}. ${open}`}>{text}</Button>;
          } },
        ]} />

        {heading('limitations')}
        <ul className="list-disc space-y-1 pl-5 text-ui text-fg-primary">
          <li>{t('workspace.report.notAssured')}</li>
          {totals.scope3 !== null && totals.scope3 !== undefined && <li>{t('workspace.report.scope3Note')}</li>}
          {totals.scope2_market_based_status === 'GRID_AVERAGE_FALLBACK' && <li>{t('workspace.report.fallbackNote')}</li>}
        </ul>
        {report.disclaimers.length > 0 && (
          <details className="text-ui text-fg-secondary"><summary className="cursor-pointer py-1">{t('workspace.report.serviceNotes')}</summary>
            <ul lang="en" className="list-disc space-y-1 pl-5">{report.disclaimers.map((d) => <li key={d}>{d}</li>)}</ul>
          </details>
        )}
        <div className="space-y-1 break-all text-caption text-fg-secondary">
          {sha256 && <p>{t('workspace.report.preparedApproved', { prepared: personName(report.prepared_by, t), approved: personName(report.approved_by, t) })}</p>}
          <p>{t('workspace.reports.method')}: {report.methodology_version}, GWP {report.gwp_basis || '—'}</p>
          <p>{t('workspace.reports.inputs')}: <span className="font-mono">{report.input_sha256}</span></p>
          {sha256 && <p>{t('workspace.report.fingerprint')}: <span className="font-mono">{sha256}</span></p>}
        </div>
      </Panel>
      {record && <LedgerRecordDrawer record={record} facilityName={facilityName[record.facility_id]} canReview={canReview} onClose={() => setRecord(null)} />}
    </div>
  );
}
