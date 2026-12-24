'use client';

// The Compliance Command Center: readiness, the supplier network, product calculations, packages and sources, and the
// older parts on disclosures and boundaries. One view at a time; the view is in the address, so it can be linked.
import { useState } from 'react';
import dynamic from 'next/dynamic';
import { useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { LoadingState } from '../../../components/ui/States';
import { Tabs } from '../../../components/ui/Tabs';
import { Select, keepInAddress, useEsgData } from './ui';
import { API, useComplianceTexts } from './compliance/texts';
import { ApplicabilityView, OverviewView, WorklistView } from './compliance/ReadinessViews';
import { EvidenceView, RequirementsView } from './compliance/RequirementViews';

const loading = () => <LoadingState rows={6} />;
const part = (load, name) => dynamic(() => load().then((m) => (name ? m[name] : m)), { loading });
const suppliers = () => import('./compliance/SupplierViews');
const calculations = () => import('./compliance/CalculationViews');
const registers = () => import('./compliance/RegisterViews');
const NetworkView = part(suppliers, 'NetworkView');
const Scope3View = part(suppliers, 'Scope3View');
const RequestsView = part(() => import('./compliance/SupplierRequest'), 'RequestsView');
const CbamView = part(calculations, 'CbamView');
const FootprintView = part(calculations, 'FootprintView');
const PackagesView = part(() => import('./compliance/PackageViews'), 'PackagesView');
const SourcesView = part(registers, 'SourcesView');
const HistoryView = part(registers, 'HistoryView');
const DisclosuresPanel = part(() => import('./DisclosuresPanel'));
const RegulatoryExportsSection = part(() => import('./RegulatoryExportsSection'));
const BaseYearPanel = part(() => import('./boundaries/BaseYearPanel'));
const OwnershipPanel = part(() => import('./boundaries/OwnershipPanel'));

const GROUPS = { readiness: ['overview', 'applicability', 'requirements', 'evidence', 'worklist'], suppliers: ['network', 'requests', 'scope3'], products: ['cbam', 'footprint'], reports: ['packages', 'sources', 'history'], boundaries: ['disclosures', 'boundary', 'base-year', 'withdrawn'] };
const WITH_PERIOD = ['overview', 'applicability', 'requirements', 'evidence', 'worklist', 'scope3', 'cbam', 'footprint', 'packages'];
const OLD = { disclosures: 'disclosures', boundary: 'boundary', 'base-year': 'baseYear', withdrawn: 'withdrawn' };

export default function ComplianceAndBoundariesPanel({ can, me, periods, facilities, types, isDemo }) {
  const { t } = useTranslation();
  const { C } = useComplianceTexts();
  const asked = useSearchParams();
  const views = Object.values(GROUPS).flat().filter((v) => v !== 'history' || can.review);
  const first = periods.length ? 'overview' : 'network'; // a supplier keeps no inventory here, so its work is in the network
  const [view, setView] = useState(views.includes(asked.get('view')) ? asked.get('view') : first);
  const [period, setPeriod] = useState(periods.find((p) => p.id === asked.get('period'))?.id || periods[0]?.id || '');
  const [framework, setFramework] = useState(asked.get('framework') || 'gri-climate-2025');
  const [request, setRequest] = useState(asked.get('request') || '');
  const [requirement, setRequirement] = useState('');
  const [who, setWho] = useState('');
  const query = period ? `?period_id=${period}` : '';
  const readiness = [...GROUPS.readiness, 'packages'].includes(view);
  const overview = useEsgData(readiness ? `${API}/overview${query}` : null);
  const matrix = useEsgData(['requirements', 'evidence'].includes(view) ? `${API}/frameworks/${encodeURIComponent(framework)}${query}` : null);
  const bangladesh = useEsgData(view === 'applicability' ? `${API}/frameworks/bd-2023${query}` : null);

  const chooseFramework = (id) => { setFramework(id); keepInAddress('framework', id); };
  const chooseRequest = (id) => { setRequest(id); keepInAddress('request', id); };
  const open = (id, to = {}) => {
    setView(id);
    keepInAddress('view', id === first ? '' : id);
    setRequirement(to.requirement || '');
    setWho(to.who || '');
    if (to.framework) chooseFramework(to.framework);
    chooseRequest(to.request || '');
  };
  const group = Object.keys(GROUPS).find((g) => GROUPS[g].includes(view));
  const name = (id) => (OLD[id] ? t(`workspace.compliancePage.${OLD[id]}`) : C(`view.${id}`));
  const shared = { me, can, period, periods, isDemo, open };
  const chosen = { overview, state: matrix, framework, setFramework: chooseFramework };
  return (
    <div className="space-y-6">
      <div className="space-y-3 print:hidden">
        <Tabs label={t('workspace.compliancePage.views')} activeTab={group} tabs={Object.keys(GROUPS).map((id) => ({ id, label: C(`group.${id}`) }))} onChange={(id) => open(GROUPS[id][0])} />
        <div className="flex flex-wrap items-end justify-between gap-3">
          <Tabs size="sm" label={C(`group.${group}`)} activeTab={view} tabs={GROUPS[group].filter((v) => views.includes(v)).map((id) => ({ id, label: name(id) }))} onChange={(id) => open(id)} />
          {WITH_PERIOD.includes(view) && periods.length > 0 && <div className="w-full sm:w-64"><Select label={C('period')} value={period} onChange={(e) => { setPeriod(e.target.value); keepInAddress('period', e.target.value); }} options={periods.map((p) => [p.id, p.name])} /></div>}
        </div>
      </div>
      <div role="tabpanel" aria-label={name(view)} data-compliance-view={view}>
        {view === 'overview' && <OverviewView state={overview} open={open} />}
        {view === 'applicability' && <ApplicabilityView state={overview} bangladesh={bangladesh} me={me} can={can} />}
        {view === 'requirements' && <RequirementsView {...chosen} opened={requirement} setOpened={setRequirement} me={me} can={can} />}
        {view === 'evidence' && <EvidenceView {...chosen} />}
        {view === 'worklist' && <WorklistView key={who} state={overview} open={open} who={who} />}
        {view === 'network' && <NetworkView {...shared} />}
        {view === 'requests' && <RequestsView {...shared} opened={request} setOpened={chooseRequest} />}
        {view === 'scope3' && <Scope3View {...shared} />}
        {view === 'cbam' && <CbamView {...shared} />}
        {view === 'footprint' && <FootprintView key={period} {...shared} facilities={facilities} types={types} />}
        {view === 'packages' && <PackagesView {...shared} overview={overview} />}
        {view === 'sources' && <SourcesView {...shared} />}
        {view === 'history' && <HistoryView />}
        {view === 'disclosures' && <DisclosuresPanel me={me} can={can} periods={periods} />}
        {view === 'boundary' && <OwnershipPanel can={can} facilities={facilities} />}
        {view === 'base-year' && <BaseYearPanel can={can} me={me} periods={periods} facilities={facilities} />}
        {view === 'withdrawn' && <RegulatoryExportsSection />}
      </div>
    </div>
  );
}
