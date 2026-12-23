// The activity ledger: every record of a period with its source, state and next step. A person enters or corrects a
// record, another person approves it. Filters, search and order are answered by the service for the whole period.
import { useRef, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { sectionHref } from '../../../config/workspaceSections';
import { Dialog } from '../../../components/ui/Dialog';
import { DateRangePicker } from '../../../components/ui/Fields';
import { FilterBar } from '../../../components/ui/FilterBar';
import { billIdOf } from './evidence/evidenceModel';
import { hasEvidenceMetadata } from '../../../lib/ledgerEvidence';
import { formatMonths } from '../../../lib/format';
import LedgerRecordDrawer from './ledger/LedgerRecordDrawer';
import RecordDialog from './ledger/RecordDialog';
import { esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, formatQuantity, keepInAddress, useAction, useEsgData } from './ui';

const PAGE = 25;
const NO_FILTERS = { facility: '', activity: '', status: '', q: '', start: '', end: '' };

export default function LedgerPanel({ me, can, types, periods, facilities, initialFilters }) {
  const { t, i18n } = useTranslation();
  const L = (key, options) => t(`workspace.ledgerPage.${key}`, options);
  const activityName = (type) => t(`workspace.activity.${type}`, type);
  const [periodId, setPeriodId] = useState((periods?.find((p) => p.id === initialFilters?.period) || periods?.find((p) => p.status === 'OPEN') || periods?.[0])?.id || '');
  const [filters, setFilters] = useState({
    ...NO_FILTERS, facility: facilities?.find((f) => f.id === initialFilters?.facility)?.id || '', status: initialFilters?.status || '',
  });
  const [sort, setSort] = useState('date');
  const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState(null); // the values the record dialog starts with
  const [rejecting, setRejecting] = useState(null);
  const [detail, setDetail] = useState(null);
  const [approved, setApproved] = useState(false); // the total needs a new calculation
  const typing = useRef(null);
  const action = useAction();
  const params = new URLSearchParams(Object.entries({
    period_id: periodId, facility_id: filters.facility, activity_type: filters.activity, status: filters.status, q: filters.q,
    active_from: filters.start, active_to: filters.end, sort, limit: PAGE, offset,
  }).filter(([, value]) => value !== ''));
  const activities = useEsgData(periodId ? `/api/esg/activities?${params}` : null);

  if (!periods?.length || !facilities?.length) {
    return <Panel title={L('title')}><p className="text-ui text-fg-secondary">{L('setupFirst')}</p></Panel>;
  }

  const allTypes = [...(types?.inventory || []), ...(types?.memo || [])];
  const facilityName = Object.fromEntries(facilities.map((f) => [f.id, f.name]));
  const period = periods.find((p) => p.id === periodId);
  const rows = activities.data?.items || [];
  const total = activities.data?.total ?? 0;
  const hasFilters = Object.values(filters).some(Boolean);
  const change = (next) => { setFilters((current) => ({ ...current, ...next })); setOffset(0); };
  const search = (value) => { clearTimeout(typing.current); typing.current = setTimeout(() => change({ q: value }), 300); };
  const name = (r) => `${activityName(r.activity_type)}, ${formatMonths(r.activity_start, r.activity_end, i18n.language)}`;

  const transition = async (record, verb, body) => {
    if (!(await action.run(() => esgSend('POST', `/api/esg/activities/${record.id}/${verb}`, body), L(`done.${verb}`)))) return false;
    setApproved(verb === 'approve');
    await activities.reload();
    // The button that was pressed is gone now; the keyboard stays on the record it belonged to.
    document.querySelector(`[data-record="${record.id}"] button`)?.focus();
    return true;
  };
  const reject = async (e) => {
    e.preventDefault();
    const comment = new FormData(e.currentTarget).get('comment');
    if (await transition(rejecting, 'reject', { comment })) setRejecting(null);
  };

  const columns = [
    { key: 'activity_type', label: t('workspace.common.activity'), render: (r) => (
      <Button variant="link" className="whitespace-nowrap text-left" onClick={() => setDetail(r)} aria-label={t('workspace.ledger.detailsFor', { activity: name(r) })}>{activityName(r.activity_type)}</Button>) },
    { key: 'facility_id', label: t('workspace.common.facility'), render: (r) => <span className="sm:whitespace-nowrap">{facilityName[r.facility_id] || r.facility_id}</span> },
    { key: 'dates', label: L('dates'), render: (r) => <span className="whitespace-nowrap">{formatMonths(r.activity_start, r.activity_end, i18n.language)}</span> },
    { key: 'quantity', label: L('quantity'), align: 'right', render: (r) => (
      <span className="whitespace-nowrap tabular-nums">{formatQuantity(r.quantity)} {r.unit}
        {r.unit_raw !== r.unit && <span className="block text-caption text-fg-muted">{L('entered')} {formatQuantity(r.quantity_raw)} {r.unit_raw}</span>}</span>) },
    { key: 'source', label: L('source'), render: (r) => (billIdOf(r)
      ? <Link href={sectionHref('evidence', { bill: billIdOf(r) })} className="text-accent underline underline-offset-4 decoration-accent/40 hover:decoration-accent">{L('openBill')}</Link>
      : <span title={r.source_ref || undefined} className="block max-w-[15rem] sm:max-w-[clamp(8rem,calc(100vw-77rem),15rem)] text-fg-secondary sm:truncate 3xl:max-w-md">{hasEvidenceMetadata(r) ? r.source_ref || r.evidence_snippet || L('document') : L('noSource')}</span>) },
    { key: 'status', label: t('workspace.common.status'), render: (r) => <><StatusBadge status={r.status} />{r.review_comment && <span className="block max-w-[16rem] text-caption text-fg-secondary">{r.review_comment}</span>}</> },
    { key: 'actions', label: L('actions'), hideLabel: true, align: 'right', render: (r) => (
      <div className="flex flex-wrap gap-2 sm:justify-end">
        {can.write && ['DRAFT', 'REJECTED'].includes(r.status) && <Button size="sm" disabled={action.busy} aria-label={`${L('submit')}: ${name(r)}`} onClick={() => transition(r, 'submit')}>{L('submit')}</Button>}
        {can.review && r.status === 'SUBMITTED' && (r.created_by === me ? <span className="text-caption text-fg-secondary">{L('otherReviewer')}</span> : <>
          <Button size="sm" disabled={action.busy} aria-label={`${L('approve')}: ${name(r)}`} onClick={() => transition(r, 'approve', {})}>{L('approve')}</Button>
          <Button size="sm" variant="ghost" disabled={action.busy} aria-label={`${L('reject')}: ${name(r)}`} onClick={() => setRejecting(r)}>{L('reject')}</Button></>)}
        {can.write && r.status === 'APPROVED' && period?.status === 'OPEN' && <Button size="sm" variant="ghost" aria-label={`${L('correct')}: ${name(r)}`} onClick={() => setEditing({
          activity_type: r.activity_type, unit: r.unit_raw, quantity: r.quantity_raw, facility_id: r.facility_id, meter_ref: r.meter_ref || '',
          activity_start: r.activity_start, activity_end: r.activity_end, supersedes_id: r.id,
        })}>{L('correct')}</Button>}
      </div>) },
  ];

  return (
    <section aria-label={L('title')} className="space-y-4">
      <FilterBar label={L('filters')} end={can.write && period?.status === 'OPEN' && <Button variant="primary" onClick={() => setEditing({})}>{L('addTitle')}</Button>}>
        <Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); setApproved(false); change({ start: '', end: '' }); keepInAddress('period', e.target.value); }}
          options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} />
        <Select label={t('workspace.common.facility')} value={filters.facility} onChange={(e) => { change({ facility: e.target.value }); keepInAddress('facility', e.target.value); }}
          options={[['', L('allFacilities')], ...facilities.map((f) => [f.id, f.name])]} />
        <Select label={t('workspace.common.activity')} value={filters.activity} onChange={(e) => change({ activity: e.target.value })}
          options={[['', L('allActivities')], ...allTypes.map((type) => [type.activity_type, activityName(type.activity_type)])]} />
        <Select label={t('workspace.common.status')} value={filters.status} onChange={(e) => change({ status: e.target.value })}
          options={[['', L('allStatuses')], ...['DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED', 'SUPERSEDED'].map((s) => [s, t(`workspace.status.${s}`)])]} />
      </FilterBar>
      <FilterBar label={L('searchAndOrder')}>
        <Input key={`search-${hasFilters}`} label={L('search')} type="search" maxLength={200} placeholder={L('searchPlaceholder')} defaultValue={filters.q} onChange={(e) => search(e.target.value)} />
        <DateRangePicker startLabel={L('from')} endLabel={L('to')} start={filters.start} end={filters.end} min={period?.start_date} max={period?.end_date} onChange={change} />
        <Select label={L('order')} value={sort} onChange={(e) => { setSort(e.target.value); setOffset(0); }}
          options={[['date', t('workspace.ledger.sortDate')], ['-date', t('workspace.ledger.sortDateDesc')], ['-quantity', t('workspace.ledger.sortQuantity')], ['status', t('workspace.ledger.sortStatus')]]} />
        {hasFilters && <Button variant="ghost" onClick={() => { change(NO_FILTERS); keepInAddress('facility', ''); }}>{L('clear')}</Button>}
      </FilterBar>

      <div className="sticky top-14 z-[3] space-y-2 bg-bg-canvas empty:hidden">
        {(action.error || action.message) && <Notice error={action.error} message={action.message} />}
        {approved && !action.error && <p className="pb-2"><Link href={sectionHref('periods', { period: periodId })} className="font-semibold text-accent underline underline-offset-4">{L('calculateNext')}</Link></p>}
      </div>

      <Loading tall state={activities} empty={L(hasFilters ? 'noMatch' : 'none')}>
        <Table caption={L('title')} rows={rows} columns={columns} rowProps={(r) => ({ 'data-record': r.id })} />
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 text-caption text-fg-secondary">
          <p><span data-ledger-range>{t('workspace.common.showing', { from: offset + 1, to: offset + rows.length, total })}</span>{' '}
            <span data-evidence-count>{L('withEvidence', { with: rows.filter(hasEvidenceMetadata).length, total: rows.length })}</span></p>
          {total > PAGE && (
            <div className="flex gap-2">
              <Button size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>{t('workspace.common.previous')}</Button>
              <Button size="sm" disabled={offset + rows.length >= total} onClick={() => setOffset(offset + PAGE)}>{t('workspace.common.next')}</Button>
            </div>
          )}
        </div>
      </Loading>
      <p className="max-w-prose text-caption text-fg-secondary" data-status-legend>{L('description')} {t('workspace.ledger.legend')} <span className="max-sm:hidden">{t('workspace.common.rowKeys')}</span></p>

      {detail && <LedgerRecordDrawer record={detail} facilityName={facilityName[detail.facility_id]} canReview={can.review} onClose={() => setDetail(null)} />}
      {editing && <RecordDialog initial={editing} period={period} facilities={facilities} types={allTypes} onClose={() => setEditing(null)}
        onSaved={(message) => { setEditing(null); action.run(() => activities.reload(), message); }} />}
      {rejecting && (
        <Dialog onClose={() => setRejecting(null)} title={L('rejectQuestion')} subtitle={`${name(rejecting)}, ${facilityName[rejecting.facility_id]}`}>
          <form onSubmit={reject} className="space-y-4" aria-label={L('confirmReject')}>
            <p className="text-ui text-fg-secondary">{L('rejectBody')}</p>
            <Input label={L('reason')} name="comment" required maxLength={2000} />
            <Notice error={action.error} />
            <div className="flex flex-wrap gap-3"><Button variant="destructive" type="submit" disabled={action.busy}>{L('confirmReject')}</Button>
              <Button variant="ghost" onClick={() => setRejecting(null)}>{t('workspace.common.cancel')}</Button></div>
          </form>
        </Dialog>
      )}
    </section>
  );
}
