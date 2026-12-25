'use client';

// Dated ownership and control of one facility. An entry is never edited: a wrong one is voided and stays visible.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../../components/ui/Dialog';
import { FilterBar } from '../../../../components/ui/FilterBar';
import { esgSend } from '../../../../lib/esgApi';
import { formatDates } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Select, Table, formValues, useAction, useEsgData } from '../ui';

const pct = (value) => `${Number(value)}%`;

export default function OwnershipPanel({ can, facilities }) {
  const { t, i18n } = useTranslation();
  const O = (key, options) => t(`workspace.boundary.${key}`, options);
  const [facilityId, setFacilityId] = useState(facilities?.[0]?.id || '');
  const [voiding, setVoiding] = useState(null);
  const [adding, setAdding] = useState(false);
  const ownership = useEsgData(facilityId ? `/api/esg/facilities/${facilityId}/ownership?limit=100` : null);
  const action = useAction();

  const add = async (e) => {
    e.preventDefault();
    const v = formValues(e.currentTarget);
    const body = { ...v, operational_control: 'operational_control' in v, financial_control: 'financial_control' in v };
    if (await action.run(() => esgSend('POST', `/api/esg/facilities/${facilityId}/ownership`, body), O('added'))) { setAdding(false); await ownership.reload(); }
  };
  const voidEntry = async (e) => {
    e.preventDefault();
    const { reason } = formValues(e.currentTarget);
    if (await action.run(() => esgSend('POST', `/api/esg/facility-ownership/${voiding}/void`, { reason }), O('voided'))) { setVoiding(null); await ownership.reload(); }
  };

  if (!facilities?.length) return <Panel title={O('title')}><p className="text-ui text-fg-secondary">{O('noFacility')}</p></Panel>;
  const control = (r) => (!r.financial_control ? O('no') : r.joint_financial_share_pct ? `${O('yes')}, ${pct(r.joint_financial_share_pct)}` : O('yes'));
  const day = (d) => formatDates(d, null, i18n.language);
  return (
    <Panel title={O('title')} description={O('description')} actions={can.admin && <Button variant="primary" onClick={() => setAdding(true)}>{O('add')}</Button>}>
      <FilterBar label={O('title')}><Select label={t('workspace.common.facility')} value={facilityId} onChange={(e) => setFacilityId(e.target.value)} options={facilities.map((f) => [f.id, f.name])} /></FilterBar>
      {!adding && !voiding && (action.error || action.message) && <Notice error={action.error} message={action.message} />}
      <Loading state={ownership} empty={O('empty')}>
        <Table caption={O('title')} rows={ownership.data?.items || []} rowProps={(r) => (r.voided_at ? { 'data-voided': true } : {})} columns={[
          { key: 'effective_from', label: O('from'), render: (r) => <span className="whitespace-nowrap">{day(r.effective_from)}</span> },
          { key: 'effective_to', label: t('workspace.s3.to'), render: (r) => <span className="whitespace-nowrap">{r.effective_to ? day(r.effective_to) : O('open')}</span> },
          { key: 'operational_control', label: O('operational'), render: (r) => O(r.operational_control ? 'yes' : 'no') },
          { key: 'financial_control', label: O('financial'), render: control },
          { key: 'equity_share_pct', label: O('equity'), align: 'right', render: (r) => <span className="tabular-nums">{pct(r.equity_share_pct)}</span> },
          { key: 'change_reason', label: O('reason'), render: (r) => <>{r.change_reason || '—'}{r.voided_at && <span className="block text-caption text-fg-secondary">{O('voidedMark')}: {r.void_reason || '—'}</span>}</> },
          ...(can.admin ? [{ key: 'actions', label: t('workspace.ledgerPage.actions'), hideLabel: true, align: 'right', render: (r) => (r.voided_at ? null : <Button size="sm" variant="ghost" onClick={() => setVoiding(r.id)}>{O('void')}</Button>) }] : []),
        ]} />
      </Loading>
      {voiding && (
        <Dialog onClose={() => setVoiding(null)} title={O('confirmVoid')}>
          <form onSubmit={voidEntry} className="space-y-4" aria-label={O('confirmVoid')}>
            <Input label={O('voidReason')} name="reason" required maxLength={2000} />
            <Notice error={action.error} />
            <Button type="submit" variant="destructive" disabled={action.busy}>{O('confirmVoid')}</Button>
          </form>
        </Dialog>
      )}
      {adding && (
        <Dialog side="right" onClose={() => setAdding(false)} title={O('add')} subtitle={facilities.find((f) => f.id === facilityId)?.name}>
          <form onSubmit={add} className="grid gap-4 sm:grid-cols-2 sm:items-start" aria-label={O('add')}>
            <Input label={O('from')} name="effective_from" type="date" required />
            <Input label={O('to')} name="effective_to" type="date" />
            <Input label={O('equity')} name="equity_share_pct" type="number" step="0.0001" min="0" max="100" required />
            <Input label={O('joint')} hint={O('jointHint')} name="joint_financial_share_pct" type="number" step="0.0001" min="0.0001" max="99.9999" />
            <fieldset className="flex flex-wrap gap-x-6 text-ui text-fg-primary sm:col-span-2">
              <legend className="sr-only">{O('title')}</legend>
              {['operational', 'financial'].map((k) => <label key={k} className="flex min-h-[44px] items-center gap-2"><input type="checkbox" name={`${k}_control`} defaultChecked /> {O(k)}</label>)}
            </fieldset>
            <div className="sm:col-span-2"><Input label={O('reason')} name="change_reason" maxLength={1000} /></div>
            <div className="space-y-3 sm:col-span-2"><Notice error={action.error} /><Button type="submit" disabled={action.busy}>{O('add')}</Button></div>
          </form>
        </Dialog>
      )}
    </Panel>
  );
}
