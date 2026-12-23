// The organisation's structure: companies, facilities (control and equity decide what counts) and reporting periods.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../components/ui/Dialog';
import { esgSend } from '../../../lib/esgApi';
import { formatDates } from '../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, formValues, useAction, useEsgData } from './ui';

const BOUNDARIES = ['operational_control', 'financial_control', 'equity_share'];

export default function SetupPanel({ canAdmin }) {
  const { t, i18n } = useTranslation();
  const O = (key, options) => t(`workspace.setupPage.${key}`, options);
  const entities = useEsgData('/api/esg/legal-entities?limit=200');
  const facilities = useEsgData('/api/esg/facilities?limit=200');
  const periods = useEsgData('/api/esg/periods?limit=200');
  const [adding, setAdding] = useState(null); // 'entity' | 'facility' | 'period'
  const action = useAction();
  const submit = (path, list, transform = (v) => v) => async (e) => {
    e.preventDefault();
    if (await action.run(() => esgSend('POST', path, transform(formValues(e.target))), O('saved'))) { setAdding(null); list.reload(); }
  };
  const companies = (entities.data?.items || []).map((le) => [le.id, le.name]);
  const companyName = Object.fromEntries(companies);
  const yesNo = (value) => O(value ? 'yes' : 'no');
  const add = (kind) => canAdmin && <Button onClick={() => setAdding(kind)}>{O(`add.${kind}`)}</Button>;

  // The three lists appear together, so that none of them pushes the next one down.
  const waiting = [entities, facilities, periods].find((list) => list.loading && !list.data);
  if (waiting) return <Loading tall state={waiting} />;

  const form = (kind, onSubmit, children) => adding === kind && (
    <Dialog side="right" onClose={() => setAdding(null)} title={O(`add.${kind}`)}>
      <form onSubmit={onSubmit} className="grid gap-4 sm:grid-cols-2" aria-label={O(`add.${kind}`)}>
        {children}
        <div className="space-y-3 sm:col-span-2"><Notice error={action.error} /><Button type="submit" variant="primary" disabled={action.busy}>{O('save')}</Button></div>
      </form>
    </Dialog>
  );
  return (
    <div className="space-y-8">
      {!adding && (action.error || action.message) && <Notice error={action.error} message={action.message} />}
      <Panel title={O('facilities')} description={O('facilitiesDescription')} actions={companies.length > 0 && add('facility')}>
        <Loading state={facilities} empty={O('noFacilities')}>
          <Table caption={O('facilities')} rows={facilities.data?.items || []} columns={[
            { key: 'name', label: O('facility'), render: (f) => <span className="font-medium">{f.name}</span> },
            { key: 'legal_entity_id', label: O('entity'), render: (f) => companyName[f.legal_entity_id] || f.legal_entity_id },
            { key: 'grid_region', label: O('region') },
            { key: 'operational_control', label: O('operational'), render: (f) => yesNo(f.operational_control) },
            { key: 'financial_control', label: O('financial'), render: (f) => yesNo(f.financial_control) },
            { key: 'equity_share_pct', label: O('equity'), align: 'right', render: (f) => `${Number(f.equity_share_pct)}%` },
          ]} />
        </Loading>
      </Panel>
      <Panel title={O('periods')} description={O('periodsDescription')} actions={add('period')}>
        <Loading state={periods} empty={O('noPeriods')}>
          <Table caption={O('periods')} rows={periods.data?.items || []} columns={[
            { key: 'name', label: O('period'), render: (p) => <span className="font-medium">{p.name}</span> },
            { key: 'dates', label: O('dates'), render: (p) => <span className="whitespace-nowrap">{formatDates(p.start_date, p.end_date, i18n.language)}</span> },
            { key: 'boundary_method', label: O('boundary'), render: (p) => O(p.boundary_method) },
            { key: 'status', label: t('workspace.common.status'), render: (p) => <StatusBadge status={p.status} /> },
            { key: 'revision', label: O('revision'), align: 'right' },
          ]} />
        </Loading>
      </Panel>
      <Panel title={O('entities')} description={O('entitiesDescription')} actions={add('entity')}>
        <Loading state={entities} empty={O('noEntities')}>
          <Table caption={O('entities')} rows={entities.data?.items || []} columns={[
            { key: 'name', label: O('name'), render: (e) => <span className="font-medium">{e.name}</span> }, { key: 'country', label: O('countryShort') }, { key: 'registration_number', label: O('registration') },
          ]} />
        </Loading>
      </Panel>

      {form('entity', submit('/api/esg/legal-entities', entities), <>
        <Input label={O('name')} name="name" required maxLength={200} />
        <Input label={O('country')} name="country" required pattern="[A-Z]{2}" placeholder="BD" />
        <Input label={O('registration')} name="registration_number" maxLength={100} />
      </>)}
      {form('facility', submit('/api/esg/facilities', facilities, (v) => ({ ...v, operational_control: v.operational_control === 'true', financial_control: v.financial_control === 'true' })), <>
        <Input label={O('facilityName')} name="name" required maxLength={200} />
        <Select label={O('entity')} name="legal_entity_id" required options={companies} />
        <Input label={O('country')} name="country" required pattern="[A-Z]{2}" placeholder="BD" />
        <Input label={O('region')} name="grid_region" required maxLength={50} hint={O('regionHint')} />
        <Select label={O('operational')} name="operational_control" options={[['true', O('yes')], ['false', O('no')]]} />
        <Select label={O('financial')} name="financial_control" options={[['true', O('yes')], ['false', O('no')]]} />
        <Input label={O('equity')} name="equity_share_pct" type="number" min="0" max="100" step="0.0001" defaultValue="100" />
      </>)}
      {form('period', submit('/api/esg/periods', periods), <>
        <Input label={O('name')} name="name" required maxLength={100} placeholder="FY2025" />
        <Select label={O('boundary')} name="boundary_method" options={BOUNDARIES.map((b) => [b, O(b)])} />
        <Input label={O('start')} name="start_date" type="date" required />
        <Input label={O('end')} name="end_date" type="date" required />
      </>)}
    </div>
  );
}
