'use client';

// Scope 3 (GHG Protocol categories 1-15): totals by category as the calculation service reports them, and the records
// behind them. A second person approves each record. The browser adds nothing up.
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../lib/esgApi';
import { sectionHref } from '../../../config/workspaceSections';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, errorText, formatQuantity, formatTonnes, keepInAddress, personName, useAction, useEsgData } from './ui';
import { latestRun } from './calculationRuns';
import { Scope3Categories } from './reports/AccountingBlocks';
import Scope3Form from './scope3/Scope3Form';

function useLatestRun(periodId) {
  const [state, setState] = useState({});
  useEffect(() => {
    let live = true;
    latestRun(periodId).then((run) => live && setState({ periodId, run }), (e) => live && setState({ periodId, error: errorText(e) }));
    return () => { live = false; };
  }, [periodId]);
  return state.periodId === periodId ? state : { loading: true };
}

export default function Scope3Panel({ can, me, periods, facilities }) {
  const { t } = useTranslation();
  const S = (key, options) => t(`workspace.s3.${key}`, options);
  const [periodId, setPeriodId] = useState((periods?.find((p) => p.status === 'OPEN') || periods?.[0])?.id || '');
  const [category, setCategory] = useState('');
  const [leavingOut, setLeavingOut] = useState(null);
  const catalog = useEsgData('/api/esg/scope3/categories');
  const records = useEsgData(periodId ? `/api/esg/scope3-records?period_id=${encodeURIComponent(periodId)}${category ? `&category=${encodeURIComponent(category)}` : ''}&limit=200` : null);
  const latest = useLatestRun(periodId);
  const action = useAction();
  if (!periods?.length) return <Panel title={S('title')}><p className="text-sm text-fg-secondary">{S('setupFirst')}</p></Panel>;

  const period = periods.find((p) => p.id === periodId);
  const categories = (catalog.data?.categories || []).map((c) => [c.key, c.name]);
  const categoryName = Object.fromEntries(categories);
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const send = async (path, body, step) => {
    const done = await action.run(() => esgSend('POST', path, body), S(`done.${step}`));
    if (done) await records.reload();
    return done;
  };
  const leaveOut = async (e) => {
    e.preventDefault();
    if (await send(`/api/esg/scope3-records/${leavingOut}/reject`, { comment: new FormData(e.currentTarget).get('comment') }, 'reject')) setLeavingOut(null);
  };
  const decision = (r) => {
    if (period?.status !== 'OPEN') return <span className="text-xs text-fg-secondary">{S('locked')}</span>;
    if (['DRAFT', 'REJECTED'].includes(r.status) && can.write) return <Button size="sm" variant="secondary" disabled={action.busy} onClick={() => send(`/api/esg/scope3-records/${r.id}/submit`, undefined, 'submit')}>{S('submit')}</Button>;
    if (r.status !== 'SUBMITTED' || !can.review) return '—';
    if (r.created_by === me) return <span className="text-xs text-fg-secondary">{S('other')}</span>;
    return (
      <div className="flex flex-wrap gap-2">
        <Button size="sm" disabled={action.busy} onClick={() => send(`/api/esg/scope3-records/${r.id}/approve`, {}, 'approve')}>{S('approve')}</Button>
        <Button size="sm" variant="secondary" disabled={action.busy} aria-expanded={leavingOut === r.id} onClick={() => setLeavingOut(leavingOut === r.id ? null : r.id)}>{S('reject')}</Button>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <Notice error={action.error || catalog.error} message={action.message} />
      <Panel title={S('title')} description={S('description')} actions={
        <div className="w-full sm:w-64"><Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); setLeavingOut(null); keepInAddress('period', e.target.value); }}
          options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} /></div>}>
        {latest.loading ? <p role="status" className="min-h-[40vh] text-sm text-fg-secondary">{t('workspace.common.loading')}</p>
          : latest.error ? <Notice error={latest.error} />
            : latest.run ? <><p className="text-xs text-fg-secondary">{S('asOf', { when: String(latest.run.created_at).replace('T', ' ').slice(0, 16) })}</p><Scope3Categories scope3={latest.run.scope3} /></>
              : <p className="text-sm text-fg-primary">{S('noRun')}</p>}
        <Link href={sectionHref('periods', { period: periodId })} className="inline-flex min-h-[44px] items-center text-sm font-semibold text-accent underline-offset-4 hover:underline">{S('openReports')}</Link>
      </Panel>

      <Panel title={S('records')} description={S('recordsDescription')} actions={
        <div className="w-full sm:w-72"><Select label={S('filter')} value={category} onChange={(e) => setCategory(e.target.value)} options={[['', S('all')], ...categories]} /></div>}>
        <Loading state={records} empty={S('noRecords')}>
          <Table caption={S('records')} rows={records.data?.items || []} columns={[
            { key: 'category', label: S('category'), render: (r) => <><span lang="en">{categoryName[r.category] || r.category}</span><span className="block text-xs text-fg-secondary">{S(`methods.${r.calculation_method}`)}</span></> },
            { key: 'activity', label: S('activity'), render: (r) => <>{r.activity_description}<span className="block text-xs text-fg-secondary">{[r.supplier_name || S('noSupplier'), r.facility_id ? facilityName[r.facility_id] || r.facility_id : S('wholeOrg'), r.source_ref].filter(Boolean).join(' · ')}</span></> },
            { key: 'dates', label: S('dates'), render: (r) => <span className="whitespace-nowrap">{r.activity_start || period?.start_date} – {r.activity_end || period?.end_date}</span> },
            { key: 'calculation', label: S('calculation'), render: (r) => <span className="font-mono text-xs">{formatQuantity(r.quantity)} {r.unit} × {Number(r.factor_kgco2e_per_unit)}<span className="block font-sans text-fg-secondary">{r.factor_source}{r.gwp_basis ? `, GWP ${r.gwp_basis}` : ''}</span></span> },
            { key: 'emissions_kg', label: S('emissions'), render: (r) => <span className="whitespace-nowrap tabular-nums">{formatTonnes(r.emissions_kg)}<span className="block text-xs text-fg-secondary">{S('beforeShare')}</span></span> },
            { key: 'status', label: S('status'), render: (r) => <><StatusBadge status={r.status} /><span className="block text-xs text-fg-secondary">{personName(r.created_by, t)}{r.reviewed_by ? ` → ${personName(r.reviewed_by, t)}` : ''}</span>{r.review_comment && <span className="block text-xs text-fg-primary">{r.review_comment}</span>}</> },
            { key: 'actions', label: S('workflow'), render: decision },
          ]} />
        </Loading>
        {leavingOut && (
          <form onSubmit={leaveOut} className="flex flex-wrap items-end gap-3" aria-label={S('confirm')}>
            <div className="w-full sm:w-96"><Input label={S('reason')} hint={S('reasonHint')} name="comment" required maxLength={2000} /></div>
            <Button type="submit" variant="secondary" disabled={action.busy}>{S('confirm')}</Button>
          </form>
        )}
      </Panel>

      {can.write && period?.status === 'OPEN' && categories.length > 0 && (
        <Panel title={S('add')} description={S('addDescription')}>
          <Scope3Form key={periodId} period={period} categories={categories} facilities={facilities} busy={action.busy} onSave={(body) => send('/api/esg/scope3-records', body, 'save')} />
        </Panel>
      )}
    </div>
  );
}
