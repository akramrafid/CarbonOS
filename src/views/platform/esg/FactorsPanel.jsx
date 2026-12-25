// Emission factor governance: cited, versioned factors approved by a second person. CarbonOS ships none. The service
// enforces the second person (an author can never approve); this page shows each factor's state and source.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../components/ui/Dialog';
import { FilterBar } from '../../../components/ui/FilterBar';
import { esgSend } from '../../../lib/esgApi';
import { Button, Loading, Notice, Panel, Select, useAction, useEsgData } from './ui';
import FactorDetails from './factors/FactorDetails';
import FactorForm from './factors/FactorForm';
import { FactorTable, GridFactorStatus } from './factors/FactorRegister';
import { bangladeshGridStatus, filterFactors } from './factors/factorGovernance';

export default function FactorsPanel({ canAdmin, me, types }) {
  const { t } = useTranslation();
  const F = (key) => t(`workspace.factors.${key}`);
  const factors = useEsgData('/api/esg/factors?limit=200');
  const platform = useEsgData('/api/esg/factors/global?limit=200');
  const action = useAction();
  const [open, setOpen] = useState(null); // the factor whose details are shown
  const [adding, setAdding] = useState(false);
  const [filters, setFilters] = useState({ status: '', activity: '' });
  const inventory = types?.inventory || [];
  const own = factors.data?.items || [];
  const reference = platform.data?.items || [];
  const settled = !factors.loading && !platform.loading;

  const create = async (body) => {
    if (!(await action.run(() => esgSend('POST', '/api/esg/factors', body), F('form.saved')))) return;
    setAdding(false);
    factors.reload();
  };
  const decided = (message) => { setOpen(null); action.run(() => factors.reload(), message); };
  const approve = async (id) => {
    if (await action.run(() => esgSend('POST', `/api/esg/factors/${id}/approve`), F('approved'))) factors.reload();
  };

  return (
    <div className="space-y-8">
      <section aria-label={F('title')} className="space-y-4">
        <FilterBar label={F('filters')} end={canAdmin && inventory.length > 0 && <Button variant="primary" onClick={() => setAdding(true)}>{F('addTitle')}</Button>}>
          <Select label={F('filterStatus')} value={filters.status} onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
            options={[['', F('allStates')], ['DRAFT', F('awaitingOption')], ['APPROVED', F('approvedOption')], ['SUPERSEDED', F('supersededOption')], ['RETIRED', F('retiredOption')], ['REJECTED', F('rejectedOption')]]} />
          <Select label={F('filterActivity')} value={filters.activity} onChange={(e) => setFilters((f) => ({ ...f, activity: e.target.value }))}
            options={[['', F('allActivities')], ...inventory.map((it) => [it.activity_type, t(`workspace.activity.${it.activity_type}`, it.activity_type)])]} />
        </FilterBar>
        {!adding && <Notice error={action.error} message={action.message} />}
        <Loading tall state={factors} empty={F('empty')}>
          <FactorTable factors={filterFactors(own, filters)} caption={F('title')} canAdmin={canAdmin} me={me} busy={action.busy} onApprove={approve} onOpen={setOpen} />
          {factors.data?.total > own.length && <p className="text-caption text-fg-secondary">{F('truncated')}</p>}
        </Loading>
        <p className="max-w-prose text-caption text-fg-secondary">{F('description')} <span className="max-sm:hidden">{t('workspace.common.rowKeys')}</span></p>
        {settled && <GridFactorStatus status={bangladeshGridStatus([...own, ...reference])} />}
      </section>

      <Panel title={F('platformTitle')} description={F('platformDescription')}>
        <Loading state={platform} empty={F('platformEmpty')}>
          <FactorTable factors={reference} caption={F('platformTitle')} onOpen={setOpen} readOnly />
        </Loading>
      </Panel>

      {adding && (
        <Dialog side="right" onClose={() => setAdding(false)} title={F('addTitle')} subtitle={F('addDescription')}>
          <FactorForm inventory={inventory} busy={action.busy} error={action.error} onSave={create} />
        </Dialog>
      )}
      {open && <FactorDetails key={open.id} factor={open} versions={[...own, ...reference].filter((f) => f.family === open.family)} canAdmin={canAdmin} me={me} onClose={() => setOpen(null)} onDecided={decided} />}
    </div>
  );
}
