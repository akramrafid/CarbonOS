'use client';

// The Compliance Hub in four parts, one at a time: disclosures, the organisational boundary, the base year that depends
// on it, and the exports that were withdrawn. The part is in the address, so it can be linked.
import { useState } from 'react';
import dynamic from 'next/dynamic';
import { useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { LoadingState } from '../../../components/ui/States';
import { Tabs } from '../../../components/ui/Tabs';
import DisclosuresPanel from './DisclosuresPanel';
import RegulatoryExportsSection from './RegulatoryExportsSection';
import { keepInAddress } from './ui';

const loading = () => <LoadingState rows={6} />;
const BaseYearPanel = dynamic(() => import('./boundaries/BaseYearPanel'), { loading });
const OwnershipPanel = dynamic(() => import('./boundaries/OwnershipPanel'), { loading });
const VIEWS = [['disclosures', 'disclosures'], ['boundary', 'boundary'], ['base-year', 'baseYear'], ['withdrawn', 'withdrawn']];

export default function ComplianceAndBoundariesPanel({ can, me, periods, facilities }) {
  const { t } = useTranslation();
  const asked = useSearchParams().get('view');
  const [view, setView] = useState(VIEWS.some(([id]) => id === asked) ? asked : 'disclosures');
  return (
    <div className="space-y-6">
      <Tabs label={t('workspace.compliancePage.views')} activeTab={view} tabs={VIEWS.map(([id, label]) => ({ id, label: t(`workspace.compliancePage.${label}`) }))}
        onChange={(id) => { setView(id); keepInAddress('view', id === 'disclosures' ? '' : id); }} />
      <div role="tabpanel" aria-label={t(`workspace.compliancePage.${VIEWS.find(([id]) => id === view)[1]}`)} data-compliance-view={view}>
        {view === 'disclosures' && <DisclosuresPanel me={me} can={can} periods={periods} />}
        {view === 'boundary' && <OwnershipPanel can={can} facilities={facilities} />}
        {view === 'base-year' && <BaseYearPanel can={can} me={me} periods={periods} facilities={facilities} />}
        {view === 'withdrawn' && <RegulatoryExportsSection />}
      </div>
    </div>
  );
}
