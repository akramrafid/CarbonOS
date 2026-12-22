// Activity-data ledger: enter or extract activity data with evidence, then submit → independent review.
import { useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { sectionHref } from '../../../config/workspaceSections';
import { billIdOf } from './evidence/evidenceModel';
import { hasEvidenceMetadata } from '../../../lib/ledgerEvidence';
import LedgerRecordDrawer from './ledger/LedgerRecordDrawer';
import { filterAndSortPage } from './ledger/ledgerPage';
import { esgFetch, esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, formValues, formatQuantity, keepInAddress, useAction, useEsgData } from './ui';

// Extracted parameter → inventory activity type and unit. Other extracted values (headcount, travel,
// freight) are Scope 3 inputs, which this ledger does not account for yet.
const EXTRACTED = { electricity: ['electricity', 'kWh'], diesel: ['diesel', 'L'], petrol: ['petrol', 'L'], lpg: ['lpg', 'kg'] };

export default function LedgerPanel({ me, can, types, periods, facilities, initialFilters }) {
  const { t } = useTranslation();
  const L = (key, options) => t(`workspace.ledgerPage.${key}`, options);
  const activityName = (type) => t(`workspace.activity.${type}`, type);
  const openPeriods = (periods || []).filter((p) => p.status === 'OPEN');
  const [periodId, setPeriodId] = useState(periods?.find((p) => p.id === initialFilters?.period)?.id || openPeriods[0]?.id || periods?.[0]?.id || '');
  const [draft, setDraft] = useState({});
  const [extraction, setExtraction] = useState(null);
  const [rejecting, setRejecting] = useState(null);
  const [approved, setApproved] = useState(false); // the total needs a new calculation
  const [filters, setFilters] = useState({
    facility: facilities?.find((f) => f.id === initialFilters?.facility)?.id || '', activity: '', status: initialFilters?.status || '',
  });
  const [offset, setOffset] = useState(0);
  const params = new URLSearchParams({ period_id: periodId, limit: '25', offset: String(offset) });
  if (filters.facility) params.set('facility_id', filters.facility);
  if (filters.activity) params.set('activity_type', filters.activity);
  if (filters.status) params.set('status', filters.status);
  const activities = useEsgData(periodId ? `/api/esg/activities?${params}` : null);
  const [detail, setDetail] = useState(null);
  const [pageQuery, setPageQuery] = useState('');
  const [pageSort, setPageSort] = useState('date');
  const pageRows = activities.data?.items || [];
  const totalRows = activities.data?.total ?? pageRows.length;
  const hasFilters = Boolean(filters.facility || filters.activity || filters.status);
  const withMetadata = pageRows.filter(hasEvidenceMetadata).length;
  const filter = (key) => (event) => { setFilters((current) => ({ ...current, [key]: event.target.value })); setOffset(0); if (key === 'facility') keepInAddress(key, event.target.value); };
  const action = useAction();
  const allTypes = [...(types?.inventory || []), ...(types?.memo || [])];
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  // Search and sort apply to the loaded page only; filters above query the server.
  const rows = filterAndSortPage(pageRows, { query: pageQuery, sort: pageSort, facilityName, activityName });
  const period = (periods || []).find((p) => p.id === periodId);
  const typeInfo = allTypes.find((type) => type.activity_type === (draft.activity_type || allTypes[0]?.activity_type));

  if (!periods?.length || !facilities?.length) {
    return <Panel title={L('title')}><p className="text-sm text-fg-secondary">{L('setupFirst')}</p></Panel>;
  }

  const create = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const body = { ...formValues(form), period_id: periodId };
    const rec = await action.run(() => esgSend('POST', '/api/esg/activities', body),
      (r) => L(r.created ? 'saved' : 'duplicate'));
    if (rec) { form.reset(); setDraft({}); setExtraction(null); activities.reload(); }
  };

  const transition = (id, verb, body) => async () => {
    if (await action.run(() => esgSend('POST', `/api/esg/activities/${id}/${verb}`, body), L(`done.${verb}`))) {
      setApproved(verb === 'approve');
      activities.reload();
    }
  };

  const reject = (id) => (e) => {
    e.preventDefault();
    transition(id, 'reject', { comment: new FormData(e.currentTarget).get('comment') })().then(() => setRejecting(null));
  };

  const extract = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    const body = new FormData();
    body.append('file', file);
    const res = await action.run(() => esgFetch('/api/esg/extract-footprint', { method: 'POST', body }),
      (r) => L('foundCount', { count: r.details.length }));
    setExtraction(res || null);
  };

  const applyExtracted = (d) => {
    const [activity_type, unit] = EXTRACTED[d.param_name];
    setDraft({
      activity_type, unit, quantity: String(d.value), source_type: 'document', source_document_id: extraction.document_id || '',
      source_ref: d.source_page ? `page ${d.source_page}` : '', evidence_snippet: d.raw_snippet
    });
  };

  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Notice error={action.error} message={action.message} />
        {approved && !action.error && <Link href={sectionHref('periods', { period: periodId })} className="inline-flex min-h-6 items-center text-sm font-semibold text-accent underline underline-offset-4">{L('calculateNext')}</Link>}
      </div>
      <Panel title={L('title')} description={L('description')}
          actions={<div className="w-full sm:w-72"><Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); setOffset(0); keepInAddress('period', e.target.value); }}
            options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} /></div>}>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4" role="group" aria-label={L('filters')}>
            <Select label={t('workspace.common.facility')} value={filters.facility} onChange={filter('facility')} options={[
              ['', L('allFacilities')], ...facilities.map((facility) => [facility.id, facility.name]),
            ]} />
            <Select label={t('workspace.common.activity')} value={filters.activity} onChange={filter('activity')} options={[
              ['', L('allActivities')], ...allTypes.map((type) => [type.activity_type, activityName(type.activity_type)]),
            ]} />
            <Select label={t('workspace.common.status')} value={filters.status} onChange={filter('status')} options={[
              ['', L('allStatuses')], ...['DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED', 'SUPERSEDED'].map((status) => [status, t(`workspace.status.${status}`)]),
            ]} />
            <div className="flex items-end"><Button variant="secondary" disabled={!hasFilters && offset === 0} onClick={() => { setFilters({ facility: '', activity: '', status: '' }); setOffset(0); keepInAddress('facility', ''); }}>{L('clear')}</Button></div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2" role="group" aria-label={t('workspace.ledger.pageTools', 'Search and sort this page')}>
            <Input
              label={t('workspace.ledger.searchPage', 'Search this page')}
              hint={t('workspace.ledger.searchHint', 'Activity, facility, meter or reference. Use the filters above to search the whole period.')}
              type="search"
              value={pageQuery}
              onChange={(e) => setPageQuery(e.target.value)}
            />
            <Select
              label={t('workspace.ledger.sortPage', 'Sort this page')}
              value={pageSort}
              onChange={(e) => setPageSort(e.target.value)}
              options={[
                ['date', t('workspace.ledger.sortDate', 'Activity start (oldest first)')],
                ['date-desc', t('workspace.ledger.sortDateDesc', 'Activity start (newest first)')],
                ['quantity-desc', t('workspace.ledger.sortQuantity', 'Quantity (largest first, within each unit)')],
                ['status', t('workspace.ledger.sortStatus', 'Status (needs attention first)')],
              ]}
            />
          </div>
            {activities.data && <p className="text-sm text-fg-secondary" data-evidence-count>{L('withEvidence', { with: withMetadata, total: pageRows.length })}</p>}
            <Loading tall state={activities} empty={L(hasFilters ? 'noMatch' : 'none')}>
              <Table caption={L('title')} rows={rows} columns={[
                { key: 'facility_id', label: t('workspace.common.facility'), render: (r) => facilityName[r.facility_id] || r.facility_id },
                { key: 'activity_type', label: t('workspace.common.activity'), render: (r) => activityName(r.activity_type) },
                {
                  key: 'quantity', label: L('quantity'), render: (r) => (
                <span className="tabular-nums">{formatQuantity(r.quantity)} {r.unit}{r.unit_raw !== r.unit && <span className="block text-xs text-fg-secondary">{L('entered')} {formatQuantity(r.quantity_raw)} {r.unit_raw}</span>}</span>) },
              {key: 'dates', label: L('dates'), render: (r) => <span className="whitespace-nowrap">{r.activity_start}<br />{r.activity_end}</span> },
              {key: 'meter_ref', label: L('meter') },
              {key: 'source', label: L('source'), render: (r) => (billIdOf(r)
                ? <Link href={sectionHref('evidence', { bill: billIdOf(r) })} className="text-sm text-accent underline underline-offset-4">{L('openBill')}</Link>
                : <span className="text-xs text-fg-secondary">{hasEvidenceMetadata(r) ? r.source_ref || r.evidence_snippet || L('document') : L('noSource')}</span>) },
              {key: 'status', label: t('workspace.common.status'), render: (r) => <span><StatusBadge status={r.status} />{r.review_comment && <span className="block text-xs text-fg-secondary">{r.review_comment}</span>}</span> },
              {key: 'actions', label: '', render: (r) => (
              <div className="flex flex-wrap gap-2">
                <Button variant="link" size="sm" onClick={() => setDetail(r)} aria-label={t('workspace.ledger.detailsFor', { activity: `${activityName(r.activity_type)}, ${r.activity_start}` })}>
                  {t('workspace.ledger.details', 'Details')}
                </Button>
                {can.write && ['DRAFT', 'REJECTED'].includes(r.status) && <Button variant="secondary" disabled={action.busy} onClick={transition(r.id, 'submit')}>{L('submit')}</Button>}
                {can.review && r.status === 'SUBMITTED' && r.created_by !== me && <>
                  <Button variant="primary" disabled={action.busy} aria-label={`${L('approve')}: ${activityName(r.activity_type)}, ${r.activity_start}`} onClick={transition(r.id, 'approve', {})}>{L('approve')}</Button>
                  <Button variant="secondary" disabled={action.busy} aria-label={`${L('reject')}: ${activityName(r.activity_type)}, ${r.activity_start}`} onClick={() => setRejecting(r.id)}>{L('reject')}</Button></>}
                {rejecting === r.id && (
                  <form onSubmit={reject(r.id)} className="flex w-full flex-col gap-2" aria-label={L('confirmReject')}>
                    <Input label={L('reason')} name="comment" required maxLength={2000} autoFocus />
                    <div className="flex gap-2"><Button type="submit" disabled={action.busy}>{L('confirmReject')}</Button>
                      <Button variant="secondary" onClick={() => setRejecting(null)}>{t('workspace.common.cancel')}</Button></div>
                  </form>)}
                {can.review && r.status === 'SUBMITTED' && r.created_by === me && <span className="text-xs text-fg-secondary">{L('otherReviewer')}</span>}
                {can.write && r.status === 'APPROVED' && period?.status === 'OPEN' && <Button variant="secondary" onClick={() => setDraft({
                  activity_type: r.activity_type, unit: r.unit_raw, quantity: r.quantity_raw, facility_id: r.facility_id, meter_ref: r.meter_ref || '',
                  activity_start: r.activity_start, activity_end: r.activity_end, supersedes_id: r.id
                })}>{L('correct')}</Button>}
              </div>) },
          ]} />
              {totalRows > 25 && (
                <div className="flex flex-wrap items-center justify-between gap-2 pt-3 text-xs text-fg-secondary">
                  <span>{t('workspace.common.showing', { from: offset + 1, to: Math.min(offset + pageRows.length, totalRows), total: totalRows })}</span>
                  <div className="flex gap-2">
                    <Button variant="secondary" size="sm" disabled={offset === 0} onClick={() => setOffset((o) => Math.max(0, o - 25))}>{t('workspace.common.previous')}</Button>
                    <Button variant="secondary" size="sm" disabled={offset + pageRows.length >= totalRows} onClick={() => setOffset((o) => o + 25)}>{t('workspace.common.next')}</Button>
                  </div>
                </div>
              )}
            </Loading>
            <p className="text-xs text-fg-secondary" data-status-legend>
              {t('workspace.ledger.legend')}
            </p>
          </Panel>

      {detail && (
        <LedgerRecordDrawer record={detail} facilityName={facilityName[detail.facility_id]} canReview={can.review} onClose={() => setDetail(null)} />
      )}

      {can.write && period?.status === 'OPEN' && (
            <Panel title={L(draft.supersedes_id ? 'correctTitle' : 'addTitle')}
              description={L('addDescription')}>
              <div className="flex flex-wrap items-center gap-3">
                <label className="cursor-pointer rounded-lg border border-border-strong px-4 py-2 text-sm text-fg-primary focus-within:ring-2 focus-within:ring-accent">
                  {L('extract')}
                  <input type="file" className="sr-only" accept=".pdf,.csv,.xlsx,.xls,.txt,.md,.docx" onChange={extract} disabled={action.busy} />
                </label>
                {draft.supersedes_id && <span className="text-xs text-fg-secondary">{L('replaces')} {draft.supersedes_id.slice(0, 8)}…</span>}
              </div>
              {extraction && (
                <Table caption={L('suggested')} rowKey="param_name" rows={extraction.details} columns={[
                  { key: 'param_name', label: t('workspace.common.activity'), render: (d) => activityName(d.param_name) },
                  { key: 'value', label: L('quantity'), render: (d) => `${formatQuantity(d.value)} ${d.unit}` },
                  { key: 'raw_snippet', label: L('found'), render: (d) => <q className="text-xs">{d.raw_snippet}</q> },
                  { key: 'confidence', label: L('confidence'), render: (d) => (d.confidence == null ? L('rule') : `${Math.round(d.confidence * 100)}%`) },
                  {
                    key: 'use', label: '', render: (d) => (EXTRACTED[d.param_name]
                      ? <Button variant="secondary" onClick={() => applyExtracted(d)}>{L('use')}</Button>
                      : <span className="text-xs text-fg-secondary">{L('notHere')}</span>)
                  },
                ]} />
              )}
              <form key={JSON.stringify(draft)} onSubmit={create} className="grid gap-3 sm:grid-cols-3 sm:items-end" aria-label={L('addTitle')}>
                <Select label={t('workspace.common.facility')} name="facility_id" defaultValue={draft.facility_id} options={facilities.map((f) => [f.id, f.name])} />
                <Select label={t('workspace.common.activity')} name="activity_type" defaultValue={draft.activity_type}
                  onChange={(e) => setDraft({ ...draft, activity_type: e.target.value, unit: '' })}
                  options={allTypes.map((type) => [type.activity_type, `${activityName(type.activity_type)} (${type.scope ? L('scope', { scope: type.scope }) : L('memo')})`])} />
                <div className="grid grid-cols-2 gap-2">
                  <Input label={L('quantity')} name="quantity" type="number" min="0" step="any" required defaultValue={draft.quantity} />
                  <Select label={t('workspace.common.unit')} name="unit" defaultValue={draft.unit || typeInfo?.canonical_unit} options={(typeInfo?.accepted_units || []).map((u) => [u, u])} />
                </div>
                <Input label={L('from')} name="activity_start" type="date" required defaultValue={draft.activity_start} min={period?.start_date} max={period?.end_date} />
                <Input label={L('to')} name="activity_end" type="date" required defaultValue={draft.activity_end} min={period?.start_date} max={period?.end_date} />
                <Input label={L('meter')} name="meter_ref" defaultValue={draft.meter_ref} maxLength={100} hint={L('meterHint')} />
                <Select label={L('quality')} name="data_quality" defaultValue={draft.data_quality || ''} required
                  hint={L('qualityHint')}
                  options={[['', L('chooseQuality')], ...['billed', 'metered', 'estimated', 'default'].map((q) => [q, L(q)])]} />
                <Input label={L('reference')} name="source_ref" defaultValue={draft.source_ref} maxLength={200} hint={L('referenceHint')} />
                <Input label={L('excerpt')} name="evidence_snippet" defaultValue={draft.evidence_snippet} maxLength={2000} />
                <input type="hidden" name="source_type" value={draft.source_type || 'manual'} />
                {draft.source_document_id && <input type="hidden" name="source_document_id" value={draft.source_document_id} />}
                {draft.supersedes_id && <input type="hidden" name="supersedes_id" value={draft.supersedes_id} />}
                <Button type="submit" disabled={action.busy}>{L('save')}</Button>
              </form>
            </Panel>
          )}
        </div>
  );
}
