'use client';

// Measures one change against the base year. A change of ownership points at its dated entry, which fixes the share and
// the date. An empty figure is sent as "not known", not as zero.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button, Input, Notice, Select, formValues } from '../ui';

const FROM_OWNERSHIP = ['acquisition', 'divestment', 'operational_control_change', 'financial_control_change', 'equity_share_change'];
const OTHER = ['merger', 'outsourcing', 'insourcing', 'methodology_change', 'data_correction'];

export default function ChangeForm({ ownership, options, facilities, busy, error, onSave }) {
  const { t } = useTranslation();
  const B = (key, o) => t(`workspace.baseYear.${key}`, o);
  const suggested = !ownership ? 'data_correction' : Number(ownership.share_before) === 0 ? 'acquisition' : Number(ownership.share_after) === 0 ? 'divestment' : 'equity_share_change';
  const [kind, setKind] = useState(suggested);
  const owned = FROM_OWNERSHIP.includes(kind);
  const name = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const save = (e) => { e.preventDefault(); onSave(formValues(e.currentTarget)); };
  return (
    <form onSubmit={save} className="grid gap-4 sm:grid-cols-2 sm:items-start" aria-label={B('recordChange')}>
      <p className="text-ui text-fg-secondary sm:col-span-2">{B('changeHelp')}</p>
      <Select label={B('kind')} name="kind" value={kind} onChange={(e) => setKind(e.target.value)} options={[...FROM_OWNERSHIP, ...OTHER].map((k) => [k, B(`kinds.${k}`)])} />
      {owned
        ? <Select label={B('ownershipEntry')} name="ownership_id" required defaultValue={ownership?.ownership_id} options={options.length ? options.map((o) => [o.ownership_id, `${name[o.facility_id] || o.facility_id}, ${o.effective_date}`]) : [['', B('none')]]} />
        : <Input label={B('effective')} name="effective_date" type="date" required />}
      {!owned && <Select label={t('workspace.common.facility')} name="facility_id" options={[['', t('workspace.s3.wholeOrg')], ...(facilities || []).map((f) => [f.id, f.name])]} />}
      {['scope1', 'scope2', 'scope3'].map((s) => <Input key={s} label={`${B(s)} (tCO₂e)`} name={`${s}_tco2e`} type="number" step="any" min={owned ? '0' : undefined} />)}
      <Input label={B('reason')} name="reason" required maxLength={2000} />
      <Input label={B('evidence')} name="evidence_ref" required maxLength={2000} />
      <div className="space-y-3 sm:col-span-2"><Notice error={error} /><Button type="submit" variant="primary" disabled={busy}>{B('recordChange')}</Button></div>
    </form>
  );
}
