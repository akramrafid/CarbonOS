// Emission factor governance: cited, versioned factors approved by a second person. CarbonOS ships none.
// Dual control is enforced by the API (the author of a draft can never approve it); this panel shows each factor's
// state, the Bangladesh grid-factor gap, and the platform's reference factors read-only.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../lib/esgApi';
import { Loading, Notice, Panel, Select, useAction, useEsgData } from './ui';
import FactorDetails from './factors/FactorDetails';
import FactorForm from './factors/FactorForm';
import { FactorTable, GridFactorStatus } from './factors/FactorRegister';
import { bangladeshGridStatus, filterFactors } from './factors/factorGovernance';

export default function FactorsPanel({ canAdmin, me, types }) {
  const { t: tr } = useTranslation();
  const factors = useEsgData('/api/esg/factors?limit=200');
  const platform = useEsgData('/api/esg/factors/global?limit=200');
  const action = useAction();
  const [open, setOpen] = useState(null); // the factor whose details are shown
  const [filters, setFilters] = useState({ status: '', activity: '' });
  const inventory = types?.inventory || [];
  const orgFactors = factors.data?.items || [];
  const platformFactors = platform.data?.items || [];
  const gridStatus = bangladeshGridStatus([...orgFactors, ...platformFactors]);
  const shown = filterFactors(orgFactors, filters);
  const truncated = typeof factors.data?.total === 'number' && factors.data.total > orgFactors.length;

  const create = async (body) => {
    const done = await action.run(() => esgSend('POST', '/api/esg/factors', body), tr('workspace.factors.form.saved'));
    if (done) factors.reload();
    return done;
  };
  const decided = (message) => { setOpen(null); action.run(() => factors.reload(), message); };
  const approve = async (id) => {
    if (await action.run(() => esgSend('POST', `/api/esg/factors/${id}/approve`), tr('workspace.factors.approved'))) factors.reload();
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
            options={[['', tr('workspace.factors.allStates', 'All states')], ['DRAFT', tr('workspace.factors.awaitingOption', 'Awaiting approval (DRAFT)')], ['APPROVED', tr('workspace.factors.approvedOption', 'Approved')],
              ['SUPERSEDED', tr('workspace.factors.supersededOption')], ['RETIRED', tr('workspace.factors.retiredOption')], ['REJECTED', tr('workspace.factors.rejectedOption')]]}
          />
          <Select
            label={tr('workspace.factors.filterActivity', 'Activity')}
            value={filters.activity}
            onChange={(e) => setFilters((f) => ({ ...f, activity: e.target.value }))}
            options={[['', tr('workspace.factors.allActivities', 'All activities')], ...inventory.map((it) => [it.activity_type, tr(`workspace.activity.${it.activity_type}`, it.activity_type)])]}
          />
        </div>
        <Loading tall state={factors} empty={tr('workspace.factors.empty', 'No factors yet. CarbonOS does not ship default factors: add the factors your organization has sourced.')}>
          <FactorTable factors={shown} caption={tr('workspace.factors.title', 'Emission factors')} canAdmin={canAdmin} me={me} busy={action.busy} onApprove={approve} onOpen={setOpen} />
          {truncated && <p className="text-xs text-fg-secondary">{tr('workspace.factors.truncated', 'Showing the first 200 factors.')}</p>}
        </Loading>
      </Panel>

      <Panel
        title={tr('workspace.factors.platformTitle', 'Platform reference factors')}
        description={tr('workspace.factors.platformDescription', 'Factors maintained for all organisations. Read-only here; only approved ones are used in calculations.')}
      >
        <Loading state={platform} empty={tr('workspace.factors.platformEmpty', 'No platform reference factors.')}>
          <FactorTable factors={platformFactors} caption={tr('workspace.factors.platformTitle', 'Platform reference factors')} onOpen={setOpen} readOnly />
        </Loading>
      </Panel>

      {canAdmin && inventory.length > 0 && (
        <Panel title={tr('workspace.factors.addTitle', 'Add a factor')} description={tr('workspace.factors.addDescription', 'Saved as a draft. A second administrator must approve it before any calculation can use it.')}>
          <FactorForm inventory={inventory} busy={action.busy} onSave={create} />
        </Panel>
      )}
      {open && <FactorDetails key={open.id} factor={open} canAdmin={canAdmin} me={me} onClose={() => setOpen(null)} onDecided={decided} />}
    </div>
  );
}
