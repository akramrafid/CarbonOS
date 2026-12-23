'use client';

// One new Scope 3 record. The factor is an approved one from the register, or a typed one with its source: CarbonOS
// offers no default. Emissions are calculated by the service when the record is saved.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button, Input, Select, formValues, useEsgData } from '../ui';

const METHODS = ['supplier_specific', 'hybrid', 'average_data', 'spend_based'];

export default function Scope3Form({ period, categories, facilities, busy, onSave }) {
  const { t } = useTranslation();
  const S = (key, o) => t(`workspace.s3.${key}`, o);
  const [factorId, setFactorId] = useState('');
  const factors = useEsgData('/api/esg/factors?status=APPROVED&limit=200');
  const usable = (factors.data?.items || []).filter((f) => f.factor_kind === 'scope3_activity');
  const factor = usable.find((f) => f.id === factorId);
  const save = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    if (await onSave({ period_id: period.id, ...formValues(form) })) { form.reset(); setFactorId(''); }
  };
  return (
    <form onSubmit={save} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 sm:items-start" aria-label={S('add')}>
      <Select label={S('category')} name="category" options={categories} required />
      <Select label={S('method')} name="calculation_method" options={METHODS.map((m) => [m, S(`methods.${m}`)])} required />
      <Select label={S('facility')} name="facility_id" options={[['', S('wholeOrg')], ...(facilities || []).map((f) => [f.id, f.name])]} />
      <Input label={S('text')} name="activity_description" required maxLength={500} />
      <Input label={S('supplier')} name="supplier_name" maxLength={200} />
      <Input label={S('sourceRef')} hint={S('sourceRefHint')} name="source_ref" maxLength={200} />
      <Input label={S('from')} hint={S('datesHint')} name="activity_start" type="date" min={period.start_date} max={period.end_date} />
      <Input label={S('to')} name="activity_end" type="date" min={period.start_date} max={period.end_date} />
      <Input label={S('quantity')} name="quantity" type="number" step="any" min="0" required />
      <Input label={S('unit')} name="unit" required maxLength={30} />
      <Select label={S('factor')} name="factor_id" value={factorId} onChange={(e) => setFactorId(e.target.value)}
        hint={factor ? `${factor.source_publisher}, ${factor.source_document} (${factor.source_year}), GWP ${factor.gwp_basis}` : null}
        options={[['', S('typed')], ...usable.map((f) => [f.id, `${f.family.split(':').pop()} v${f.version}: ${Number(f.kgco2e_per_unit)} kg CO₂e/${f.unit}`])]} />
      {!factorId && (
        <>
          <Input label={S('factorValue')} name="factor_kgco2e_per_unit" type="number" step="any" min="0" required />
          <Input label={S('factorSource')} name="factor_source" required maxLength={400} />
          <Select label={S('gwp')} name="gwp_basis" options={[['', S('gwpUnknown')], ['AR6', 'IPCC AR6'], ['AR5', 'IPCC AR5'], ['AR4', 'IPCC AR4']]} />
        </>
      )}
      {period.boundary_method === 'equity_share' && <Input label={S('shareNote')} hint={S('shareHint')} name="share_note" maxLength={500} />}
      <Select label={S('quality')} name="data_quality" options={[['', S('gwpUnknown')], ...['metered', 'billed', 'estimated', 'default'].map((q) => [q, t(`workspace.ledgerPage.${q}`)])]} />
      <Input label={S('uncertainty')} hint={S('uncertaintyHint')} name="uncertainty_pct" type="number" step="any" min="0" max="1000" />
      <div className="sm:self-end"><Button type="submit" variant="secondary" disabled={busy}>{S('save')}</Button></div>
    </form>
  );
}
