// Emission factor governance: cited, versioned factors approved by a second person. CarbonOS ships none.
// Dual control is enforced by the API (the author of a draft can never approve it); this panel shows each factor's
// state, the Bangladesh grid-factor gap, and the platform's reference factors read-only.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, formValues, useAction, useEsgData } from './ui';
import { FactorTable, GridFactorStatus } from './factors/FactorRegister';
import { bangladeshGridStatus, filterFactors } from './factors/factorGovernance';

export default function FactorsPanel({ canAdmin, me, types }) {
  const { t: tr } = useTranslation();
  const factors = useEsgData('/api/esg/factors?limit=200');
  const platform = useEsgData('/api/esg/factors/global?limit=200');
  const action = useAction();
  const [filters, setFilters] = useState({ status: '', activity: '' });
  const inventory = types?.inventory || [];
  const orgFactors = factors.data?.items || [];
  const platformFactors = platform.data?.items || [];
  const gridStatus = bangladeshGridStatus([...orgFactors, ...platformFactors]);
  const shown = filterFactors(orgFactors, filters);
  const truncated = typeof factors.data?.total === 'number' && factors.data.total > orgFactors.length;

  const create = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const v = formValues(form);
    const type = inventory.find((it) => it.activity_type === v.activity_type);
    const body = { ...v, unit: type?.canonical_unit, source_year: Number(v.source_year),
                   method: type?.scope === '1' ? 'direct' : v.method,
                   factor_kind: type?.scope === '1' ? undefined : v.factor_kind };
    if (await action.run(() => esgSend('POST', '/api/esg/factors', body), 'Factor saved as DRAFT. A second admin must approve it.')) {
      form.reset();
      factors.reload();
    }
  };

  const approve = async (id) => {
    if (await action.run(() => esgSend('POST', `/api/esg/factors/${id}/approve`), 'Factor approved.')) factors.reload();
  };

  return (
    <div className="space-y-6">
      <Panel
        title={tr('workspace.factors.title', 'Emission factors')}
        description={tr('workspace.factors.description', 'Every factor carries its publisher, document and year and must be approved by someone other than its author. Approved factors never change; a new publication is a new version.')}
      >
        <Notice error={action.error} message={action.message} />
        {!factors.loading && <GridFactorStatus status={gridStatus} />}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" role="group" aria-label={tr('workspace.factors.filters', 'Factor filters')}>
          <Select
            label={tr('workspace.factors.filterStatus', 'Approval state')}
            value={filters.status}
            onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
            options={[['', tr('workspace.factors.allStates', 'All states')], ['DRAFT', tr('workspace.factors.awaitingOption', 'Awaiting approval (DRAFT)')], ['APPROVED', tr('workspace.factors.approvedOption', 'Approved')]]}
          />
          <Select
            label={tr('workspace.factors.filterActivity', 'Activity')}
            value={filters.activity}
            onChange={(e) => setFilters((f) => ({ ...f, activity: e.target.value }))}
            options={[['', tr('workspace.factors.allActivities', 'All activities')], ...inventory.map((it) => [it.activity_type, it.activity_type])]}
          />
        </div>
        <Loading tall state={factors} empty={tr('workspace.factors.empty', 'No factors yet. CarbonOS does not ship default factors: add the factors your organization has sourced.')}>
          <FactorTable factors={shown} caption={tr('workspace.factors.title', 'Emission factors')} canAdmin={canAdmin} me={me} busy={action.busy} onApprove={approve} />
          {truncated && <p className="text-xs text-fg-secondary">{tr('workspace.factors.truncated', 'Showing the first 200 factors.')}</p>}
        </Loading>
      </Panel>

      <Panel
        title={tr('workspace.factors.platformTitle', 'Platform reference factors')}
        description={tr('workspace.factors.platformDescription', 'Factors maintained for all organisations. Read-only here; only approved ones are used in calculations.')}
      >
        <Loading state={platform} empty={tr('workspace.factors.platformEmpty', 'No platform reference factors.')}>
          <FactorTable factors={platformFactors} caption={tr('workspace.factors.platformTitle', 'Platform reference factors')} readOnly />
        </Loading>
      </Panel>

      {canAdmin && (
        <Panel title={tr('workspace.factors.addTitle', 'Add a factor')} description={tr('workspace.factors.addDescription', 'Saved as a draft. A second administrator must approve it before any calculation can use it.')}>
          <form onSubmit={create} className="grid gap-3 sm:grid-cols-3 sm:items-end" aria-label="New emission factor">
            <Input label="Factor family" name="family" required pattern="[A-Za-z0-9._\-]+" hint="Same family = new version" />
            <Select label="Activity" name="activity_type" options={inventory.map((it) => [it.activity_type, `${it.activity_type} (Scope ${it.scope}, per ${it.canonical_unit})`])} />
            <Select label="Scope 2 method" name="method" hint="Ignored for Scope 1 (direct)" options={[['location', 'Location-based'], ['market', 'Market-based']]} />
            <Select label="Factor kind" name="factor_kind"
                    hint="Location-based electricity must be the grid average. CDM combined margins are rejected."
                    options={[['', 'Not applicable (Scope 1)'], ['grid_average', 'Grid average'],
                              ['supplier_specific', 'Supplier-specific (market-based)'], ['residual_mix', 'Residual mix (market-based)']]} />
            <Input label="kgCO₂e per canonical unit" name="kgco2e_per_unit" type="number" min="0" step="any" required />
            <Input label="Region" name="region" required hint="Matched to facility factor region" />
            <Select label="GWP basis" name="gwp_basis" options={[['AR6', 'IPCC AR6 (default)'], ['AR5', 'IPCC AR5'], ['AR4', 'IPCC AR4']]} />
            <Input label="Valid from" name="valid_from" type="date" required />
            <Input label="Valid to" name="valid_to" type="date" />
            <Input label="Publisher" name="source_publisher" required maxLength={200} />
            <Input label="Document" name="source_document" required maxLength={300} />
            <Input label="Table / page ref" name="source_table_ref" maxLength={200} />
            <Input label="Source year" name="source_year" type="number" min="1990" max="2100" required />
            <Input label="Source URL" name="source_url" type="url" maxLength={500} />
            <Button type="submit" disabled={action.busy}>Save draft factor</Button>
          </form>
        </Panel>
      )}
    </div>
  );
}
