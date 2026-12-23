'use client';

// Scope 3 (GHG Protocol categories 1-15): totals by category as the calculation service reports them, and the records
// behind them. A second person approves each record. The browser adds nothing up.
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../components/ui/Dialog';
import { FilterBar } from '../../../components/ui/FilterBar';
import { LoadingState } from '../../../components/ui/States';
import { CATEGORIES_BN, serviceName } from '../../../content/workspace/serviceNames';
import { esgSend } from '../../../lib/esgApi';
import { formatMoment, formatMonths } from '../../../lib/format';
import { sectionHref } from '../../../config/workspaceSections';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, errorText, formatQuantity, formatTonnes, keepInAddress, personName, useAction, useEsgData } from './ui';
import { latestRun } from './calculationRuns';
import { Scope3Categories } from './reports/AccountingBlocks';
import { CategoryMap } from './scope3/CategoryMap';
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
  const { t, i18n } = useTranslation();
  const S = (key, options) => t(`workspace.s3.${key}`, options);
  const [periodId, setPeriodId] = useState((periods?.find((p) => p.status === 'OPEN') || periods?.[0])?.id || '');
  const [category, setCategory] = useState('');
  const [leavingOut, setLeavingOut] = useState(null); // the record that a reviewer leaves out
  const [adding, setAdding] = useState(false);
  const catalog = useEsgData('/api/esg/scope3/categories');
  const records = useEsgData(periodId ? `/api/esg/scope3-records?period_id=${encodeURIComponent(periodId)}${category ? `&category=${encodeURIComponent(category)}` : ''}&limit=200` : null);
  const latest = useLatestRun(periodId);
  const action = useAction();
  if (!periods?.length) return <Panel title={S('title')}><p className="text-ui text-fg-secondary">{S('setupFirst')}</p></Panel>;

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
    if (await send(`/api/esg/scope3-records/${leavingOut.id}/reject`, { comment: new FormData(e.currentTarget).get('comment') }, 'reject')) setLeavingOut(null);
  };
  const decision = (r) => {
    if (period?.status !== 'OPEN') return <span className="text-caption text-fg-secondary">{S('locked')}</span>;
    if (['DRAFT', 'REJECTED'].includes(r.status) && can.write) return <Button size="sm" variant="secondary" disabled={action.busy} onClick={() => send(`/api/esg/scope3-records/${r.id}/submit`, undefined, 'submit')}>{S('submit')}</Button>;
    if (r.status !== 'SUBMITTED' || !can.review) return null;
    if (r.created_by === me) return <span className="text-caption text-fg-secondary">{S('other')}</span>;
    return (
      <div className="flex flex-wrap gap-2 sm:justify-end">
        <Button size="sm" disabled={action.busy} onClick={() => send(`/api/esg/scope3-records/${r.id}/approve`, {}, 'approve')}>{S('approve')}</Button>
        <Button size="sm" variant="ghost" disabled={action.busy} onClick={() => setLeavingOut(r)}>{S('reject')}</Button>
      </div>
    );
  };

  const scope3 = latest.run?.scope3;
  const name = (key) => serviceName(CATEGORIES_BN, key, categoryName[key], i18n.language);
  const offered = categories.map(([key]) => [key, name(key)]);
  return (
    <div className="space-y-8">
      <FilterBar label={S('title')} end={can.write && period?.status === 'OPEN' && categories.length > 0 && <Button variant="primary" onClick={() => setAdding(true)}>{S('add')}</Button>}>
        <Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); setLeavingOut(null); keepInAddress('period', e.target.value); }}
          options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} />
      </FilterBar>
      {!adding && !leavingOut && (action.error || catalog.error || action.message) && <Notice error={action.error || catalog.error} message={action.message} />}
      <Panel title={S('title')} description={S('description')} actions={<Link href={sectionHref('periods', { period: periodId })} className="text-ui font-semibold text-accent underline underline-offset-4">{S('openReports')}</Link>}>
        {latest.loading ? <div className="min-h-[40vh]"><LoadingState rows={6} /></div>
          : latest.error ? <Notice error={latest.error} />
            : latest.run ? <>{scope3?.categories && <CategoryMap categories={scope3.categories} names />}<Scope3Categories scope3={scope3} listEmpty={false} /><p className="text-caption text-fg-secondary">{S('asOf', { when: formatMoment(latest.run.created_at, i18n.language) })}</p></>
              : <p className="text-ui text-fg-primary">{S('noRun')}</p>}
      </Panel>

      <Panel title={S('records')} description={S('recordsDescription')} actions={
        <div className="w-full sm:w-80"><Select label={S('filter')} value={category} onChange={(e) => setCategory(e.target.value)} options={[['', S('all')], ...offered]} /></div>}>
        <Loading state={records} empty={S('noRecords')}>
          <Table caption={S('records')} rows={records.data?.items || []} columns={[
            { key: 'category', label: S('category'), render: (r) => <div className="max-w-xs"><span className="font-medium">{name(r.category)}</span><span className="block text-caption text-fg-secondary">{S(`methods.${r.calculation_method}`)}</span></div> },
            { key: 'activity', label: S('activity'), render: (r) => <div className="max-w-xs">{r.activity_description}<span className="block text-caption text-fg-secondary">{[r.supplier_name || S('noSupplier'), r.facility_id ? facilityName[r.facility_id] || r.facility_id : S('wholeOrg'), r.source_ref].filter(Boolean).join(', ')}</span></div> },
            { key: 'dates', label: S('dates'), render: (r) => <span className="whitespace-nowrap">{formatMonths(r.activity_start || period?.start_date, r.activity_end || period?.end_date, i18n.language)}</span> },
            { key: 'calculation', label: S('calculation'), render: (r) => <div className="max-w-xs"><span className="whitespace-nowrap tabular-nums">{formatQuantity(r.quantity)} {r.unit} × {Number(r.factor_kgco2e_per_unit)}</span><span className="block text-caption text-fg-secondary">{r.factor_source}{r.gwp_basis ? `, GWP ${r.gwp_basis}` : ''}</span></div> },
            { key: 'emissions_kg', label: S('emissions'), align: 'right', render: (r) => <span className="whitespace-nowrap tabular-nums"><span className="font-semibold">{formatTonnes(r.emissions_kg)}</span><span className="block text-caption text-fg-secondary">{S('beforeShare')}</span></span> },
            { key: 'status', label: S('status'), render: (r) => <><StatusBadge status={r.status} /><span className="block text-caption text-fg-secondary">{personName(r.created_by, t)}{r.reviewed_by ? ` → ${personName(r.reviewed_by, t)}` : ''}</span>{r.review_comment && <span className="block text-caption text-fg-primary">{r.review_comment}</span>}</> },
            { key: 'actions', label: S('workflow'), hideLabel: true, align: 'right', render: decision },
          ]} />
        </Loading>
      </Panel>

      {adding && (
        <Dialog side="right" onClose={() => setAdding(false)} title={S('add')} subtitle={S('addDescription')}>
          <Scope3Form key={periodId} period={period} categories={offered} facilities={facilities} busy={action.busy} error={action.error}
            onSave={async (body) => { if (await send('/api/esg/scope3-records', body, 'save')) setAdding(false); }} />
        </Dialog>
      )}
      {leavingOut && (
        <Dialog onClose={() => setLeavingOut(null)} title={S('confirm')} subtitle={leavingOut.activity_description}>
          <form onSubmit={leaveOut} className="space-y-4" aria-label={S('confirm')}>
            <Input label={S('reason')} hint={S('reasonHint')} name="comment" required maxLength={2000} />
            <Notice error={action.error} />
            <Button type="submit" variant="destructive" disabled={action.busy}>{S('confirm')}</Button>
          </form>
        </Dialog>
      )}
    </div>
  );
}
