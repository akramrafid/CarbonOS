'use client';

// Two comparisons: the meters behind a meter with that meter, and a supply meter with the approved records of its bills.
// Neither changes anything. The bill stays the source of the ledger.
import Link from 'next/link';
import { sectionHref } from '../../../../config/workspaceSections';
import { formatDates } from '../../../../lib/format';
import { Loading, Panel, Table, useEsgData } from '../ui';
import { figure, percent, shownUnit } from './monitoringModel';
import { Chip, HATCH, Simulated } from './parts';
import { METERS, useMonitoringTexts } from './texts';

export default function CompareView({ facility, range, can }) {
  const { M, language, code } = useMonitoringTexts();
  const balance = useEsgData(`${METERS}/balance?${new URLSearchParams({ facility_id: facility.id, start: range.start, end: range.end })}`);
  const bills = useEsgData(`${METERS}/bills?${new URLSearchParams({ facility_id: facility.id })}`);
  const rows = (balance.data?.items || []).flatMap((i) => [
    { id: i.point_id, kind: 'whole', name: i.name, amount: i.amount, share: i.share, unit: i.unit, simulated: i.simulated, verdict: i.verdict, part: 1 },
    ...i.below.map((b) => ({ id: `${i.point_id}${b.point_id}`, kind: 'part', name: b.name, amount: b.amount, share: b.share, unit: i.unit, part: b.amount / i.amount })),
    { id: `${i.point_id}rest`, kind: 'rest', name: M('flow.rest'), amount: i.rest, share: null, unit: i.unit, part: i.rest === null ? null : i.rest / i.amount }]);
  const signed = (v) => (v === null ? '—' : `${Number(v) > 0 ? '+' : ''}${figure(v)}`);
  return (
    <div className="space-y-10">
      <Panel title={M('compare.balance')} description={M('compare.balanceNote')} data-balance>
        <Loading state={balance}>
          {rows.length === 0 ? <p className="text-ui text-fg-secondary">{M('compare.noTree')}</p> : (
            <Table caption={M('table', { what: M('compare.balance') })} rows={rows} rowProps={(r) => ({ 'data-balance-row': r.kind })} columns={[
              { key: 'name', label: M('compare.meter'), render: (r) => <span className={r.kind === 'whole' ? 'font-semibold' : 'sm:pl-5'}>{r.name}{r.simulated && <Simulated className="ml-2" />}</span> },
              { key: 'amount', label: formatDates(range.start, range.end, language), align: 'right', render: (r) => <span className="whitespace-nowrap tabular-nums">{r.amount === null ? M('compare.notKnown') : `${figure(r.amount)} ${shownUnit(r.unit)}`}</span> },
              { key: 'part', label: M('compare.part'), render: (r) => (Number.isFinite(r.part) && r.part >= 0 ? <Part {...r} /> : '—') },
              { key: 'share', label: M('meter.covered'), align: 'right', render: (r) => (r.share === null ? '—' : <span className="tabular-nums">{percent(r.share)} %</span>) },
              { key: 'verdict', label: M('compare.result'), render: (r) => (r.verdict ? <Chip group="verdict" value={r.verdict} /> : '—') },
            ]} />)}
          {balance.data?.wiring_changed?.length > 0 && <p className="text-ui text-fg-secondary">{M('compare.changed', { codes: balance.data.wiring_changed.join(', ') })}</p>}
        </Loading>
      </Panel>
      <Panel title={M('compare.bills')} description={M('compare.billsNote')} data-bills>
        <Loading state={bills} empty={M('compare.noBills')}>
          <Table caption={M('table', { what: M('compare.bills') })} rowKey="record_id" rows={bills.data?.items || []} rowProps={(r) => ({ 'data-bill': r.verdict })} columns={[
            { key: 'code', label: M('compare.meter'), render: (r) => <>{r.code}<span className="block text-caption text-fg-secondary">{M('compare.number', { number: r.meter_ref })}</span>{r.simulated && <Simulated />}</> },
            { key: 'start', label: M('period'), render: (r) => <>{formatDates(r.start, r.end, language)}{!can.facilityOnly && <Link href={sectionHref('ledger', { facility: facility.id })} className="block text-caption text-accent underline underline-offset-4">{M('detail.openRecord')}</Link>}</> },
            { key: 'meter', label: M('compare.meterSays'), align: 'right', render: (r) => <span className="whitespace-nowrap tabular-nums">{figure(r.meter)}<span className="block text-caption text-fg-secondary">{M('flow.measured', { share: percent(r.measured_share) })}</span></span> },
            { key: 'bill', label: M('compare.billSays'), align: 'right', render: (r) => <span className="whitespace-nowrap tabular-nums">{figure(r.bill)} {shownUnit(r.unit)}</span> },
            { key: 'difference', label: M('compare.difference'), align: 'right', render: (r) => <span className="whitespace-nowrap tabular-nums">{signed(r.difference)}{r.difference_pct !== null && <span className="block text-caption text-fg-secondary">{signed(r.difference_pct)} %</span>}</span> },
            { key: 'verdict', label: M('compare.result'), render: (r) => <><Chip group="verdict" value={r.verdict} />{r.reason && <span className="block max-w-[16rem] text-caption text-fg-secondary">{code('verdictWhy', r.reason)}</span>}</> },
          ]} />
        </Loading>
      </Panel>
      <Panel title={M('compare.ledger')} data-ledger-rule><p className="max-w-prose text-ui text-fg-secondary">{M('compare.ledgerNote')}</p></Panel>
    </div>
  );
}

/** The size of a part as a bar. The figure stands beside it; what nobody measured separately is hatched, as everywhere. */
function Part({ part, kind }) {
  return (
    <span className="flex items-center gap-3 max-sm:justify-end">
      <span aria-hidden="true" className="h-2 w-24 shrink-0 bg-bg-muted sm:w-32"><span className={`block h-full ${kind === 'rest' ? 'text-border-strong' : 'bg-accent'}`} style={{ width: `${Math.min(1, part) * 100}%`, ...(kind === 'rest' ? HATCH : {}) }} /></span>
      <span className="tabular-nums">{percent(part)} %</span>
    </span>
  );
}
