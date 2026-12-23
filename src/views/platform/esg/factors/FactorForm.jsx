'use client';

// A new draft factor with its source. Everything the calculation or an auditor needs later is asked for here.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button, Input, Select, formValues } from '../ui';

const SCOPE3 = 'scope3_activity';
const KINDS = { location: ['grid_average'], market: ['supplier_specific', 'residual_mix'] };

export default function FactorForm({ inventory, busy, onSave }) {
  const { t } = useTranslation();
  const L = (key, options) => t(`workspace.factors.form.${key}`, options);
  const [activity, setActivity] = useState(inventory[0]?.activity_type || '');
  const [method, setMethod] = useState('location');
  const type = inventory.find((it) => it.activity_type === activity);
  const chain = type?.scope === '1' ? ['upstream_fuel'] : ['upstream_energy', 'td_loss'];
  const kinds = activity === SCOPE3 ? [SCOPE3] : method === 'scope3' ? chain : type?.scope === '1' ? [] : KINDS[method];
  const methods = activity === SCOPE3 ? ['scope3'] : type?.scope === '1' ? ['direct', 'scope3'] : ['location', 'market', 'scope3'];
  const chosen = methods.includes(method) ? method : methods[0];
  const save = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const v = formValues(form);
    const done = await onSave({ ...v, unit: v.unit || type?.canonical_unit, source_year: Number(v.source_year),
      source_page_number: v.source_page_number ? Number(v.source_page_number) : undefined });
    if (done) form.reset();
  };
  return (
    <form onSubmit={save} className="grid gap-3 sm:grid-cols-3 sm:items-start" aria-label={t('workspace.factors.addTitle')}>
      <Input label={L('family')} hint={L('familyHint')} name="family" required pattern="[A-Za-z0-9._\-]+" maxLength={80} />
      <Select label={L('activity')} name="activity_type" value={activity} onChange={(e) => setActivity(e.target.value)}
        options={[...inventory.map((it) => [it.activity_type, `${t(`workspace.activity.${it.activity_type}`, it.activity_type)} (Scope ${it.scope}, ${it.canonical_unit})`]), [SCOPE3, t(`workspace.activity.${SCOPE3}`)]]} />
      <Select label={L('method')} hint={L('methodHint')} name="method" value={chosen} onChange={(e) => setMethod(e.target.value)} options={methods.map((m) => [m, m === 'direct' ? 'Scope 1' : L(m)])} />
      <Select label={L('kind')} hint={L('kindHint')} name="factor_kind" options={kinds.length ? kinds.map((k) => [k, L(`kinds.${k}`)]) : [['', L('kindNone')]]} />
      <Input label={L('value')} name="kgco2e_per_unit" type="number" min="0" step="any" required />
      {activity === SCOPE3 && <Input label={L('unit')} name="unit" required maxLength={10} />}
      <Input label={L('region')} hint={L('regionHint')} name="region" required maxLength={50} />
      <Select label={L('gwp')} name="gwp_basis" options={[['AR6', 'IPCC AR6'], ['AR5', 'IPCC AR5'], ['AR4', 'IPCC AR4']]} />
      <Input label={L('from')} name="valid_from" type="date" required />
      <Input label={L('to')} name="valid_to" type="date" />
      <Input label={L('publisher')} name="source_publisher" required maxLength={200} />
      <Input label={L('document')} name="source_document" required maxLength={300} />
      <Input label={L('edition')} name="source_version" maxLength={100} />
      <Input label={L('year')} name="source_year" type="number" min="1990" max="2100" required />
      <Input label={L('table')} name="source_table_ref" maxLength={200} />
      <Input label={L('page')} name="source_page_number" type="number" min="1" step="1" />
      <Input label={L('url')} name="source_url" type="url" maxLength={500} />
      <Input label={L('sha')} hint={L('shaHint')} name="source_file_sha256" pattern="[0-9a-fA-F]{64}" maxLength={64} />
      <Input label={L('uncertainty')} hint={L('uncertaintyHint')} name="uncertainty_pct" type="number" min="0" max="1000" step="any" />
      <Input label={L('uncertaintySource')} name="uncertainty_source" maxLength={1000} />
      <Input label={L('methodology')} name="methodology" maxLength={4000} />
      <div className="sm:self-end"><Button type="submit" variant="secondary" disabled={busy}>{L('save')}</Button></div>
    </form>
  );
}
