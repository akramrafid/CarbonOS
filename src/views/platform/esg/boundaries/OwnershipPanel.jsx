'use client';

// Dated ownership and control of one facility. An entry is never edited: a wrong one is voided and stays visible.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, Table, formValues, useAction, useEsgData } from '../ui';

const pct = (value) => `${Number(value)}%`;

export default function OwnershipPanel({ can, facilities, onChanged }) {
  const { t } = useTranslation();
  const O = (key, options) => t(`workspace.boundary.${key}`, options);
  const [facilityId, setFacilityId] = useState(facilities?.[0]?.id || '');
  const [voiding, setVoiding] = useState(null);
  const ownership = useEsgData(facilityId ? `/api/esg/facilities/${facilityId}/ownership?limit=100` : null);
  const action = useAction();
  const saved = async () => { await ownership.reload(); onChanged(); };

  const add = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const v = formValues(form);
    const body = { ...v, operational_control: 'operational_control' in v, financial_control: 'financial_control' in v };
    if (await action.run(() => esgSend('POST', `/api/esg/facilities/${facilityId}/ownership`, body), O('added'))) { form.reset(); await saved(); }
  };
  const voidEntry = async (e) => {
    e.preventDefault();
    const { reason } = formValues(e.currentTarget);
    if (await action.run(() => esgSend('POST', `/api/esg/facility-ownership/${voiding}/void`, { reason }), O('voided'))) { setVoiding(null); await saved(); }
  };

  if (!facilities?.length) return <Panel title={O('title')}><p className="text-sm text-fg-secondary">{O('noFacility')}</p></Panel>;
  const control = (r) => (!r.financial_control ? O('no') : r.joint_financial_share_pct ? `${O('yes')}, ${pct(r.joint_financial_share_pct)}` : O('yes'));
  return (
    <Panel title={O('title')} description={O('description')} actions={
      <div className="w-full sm:w-64"><Select label={t('workspace.common.facility')} value={facilityId} onChange={(e) => { setFacilityId(e.target.value); setVoiding(null); }} options={facilities.map((f) => [f.id, f.name])} /></div>}>
      <Notice error={action.error} message={action.message} />
      <Loading state={ownership} empty={O('empty')}>
        <Table caption={O('title')} rows={ownership.data?.items || []} columns={[
          { key: 'effective_from', label: O('from') },
          { key: 'effective_to', label: t('workspace.s3.to'), render: (r) => r.effective_to || O('open') },
          { key: 'operational_control', label: O('operational'), render: (r) => O(r.operational_control ? 'yes' : 'no') },
          { key: 'financial_control', label: O('financial'), render: control },
          { key: 'equity_share_pct', label: O('equity'), render: (r) => pct(r.equity_share_pct) },
          { key: 'change_reason', label: O('reason'), render: (r) => <>{r.change_reason || '—'}{r.voided_at && <span className="block text-xs text-fg-secondary">{O('voidedMark')}: {r.void_reason || '—'}</span>}</> },
          ...(can.admin ? [{ key: 'actions', label: t('workspace.ledgerPage.actions'), render: (r) => (r.voided_at ? O('voidedMark') : (
            <Button size="sm" variant="secondary" onClick={() => setVoiding(voiding === r.id ? null : r.id)} aria-expanded={voiding === r.id}>{O('void')}</Button>)) }] : []),
        ]} />
      </Loading>
      {voiding && (
        <form onSubmit={voidEntry} className="flex flex-wrap items-end gap-3" aria-label={O('confirmVoid')}>
          <div className="w-full sm:w-96"><Input label={O('voidReason')} name="reason" required maxLength={2000} /></div>
          <Button type="submit" variant="secondary" disabled={action.busy}>{O('confirmVoid')}</Button>
        </form>
      )}
      {can.admin && (
        <form onSubmit={add} className="grid gap-3 border-t border-border-subtle pt-4 sm:grid-cols-2 lg:grid-cols-3 sm:items-start" aria-label={O('add')}>
          <Input label={O('from')} name="effective_from" type="date" required />
          <Input label={O('to')} name="effective_to" type="date" />
          <Input label={O('equity')} name="equity_share_pct" type="number" step="0.0001" min="0" max="100" required />
          <Input label={O('joint')} hint={O('jointHint')} name="joint_financial_share_pct" type="number" step="0.0001" min="0.0001" max="99.9999" />
          <Input label={O('reason')} name="change_reason" maxLength={1000} />
          <fieldset className="flex flex-wrap gap-x-6 text-sm text-fg-primary">
            <legend className="sr-only">{O('title')}</legend>
            {['operational', 'financial'].map((k) => <label key={k} className="flex min-h-[44px] items-center gap-2"><input type="checkbox" name={`${k}_control`} defaultChecked /> {O(k)}</label>)}
          </fieldset>
          <div><Button type="submit" variant="secondary" disabled={action.busy}>{O('add')}</Button></div>
        </form>
      )}
    </Panel>
  );
}
