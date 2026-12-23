'use client';

// Climate Intelligence: estimates for the next months, months worth a check, and how well both have worked so far.
// Everything is read from approved records. Nothing on this page changes the ledger.
import { useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { CapabilityStatus } from '../../../../components/ui/CapabilityStatus';
import { Tabs } from '../../../../components/ui/Tabs';
import { keepInAddress } from '../ui';
import AlertsView from './AlertsView';
import ForecastView from './ForecastView';
import ReviewView from './ReviewView';
import { useClimateTexts } from './texts';

const VIEWS = { forecast: ['forecastTab', 'climate_forecast'], alerts: ['alertsTab', 'climate_anomalies'], review: ['reviewTab', null] };

export default function ClimatePanel({ can, facilities, types }) {
  const { C } = useClimateTexts();
  const asked = useSearchParams().get('view');
  const [view, setView] = useState(asked in VIEWS ? asked : 'forecast');
  const names = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const [label, capability] = VIEWS[view];
  const shared = { can, facilities: facilities || [], names, types };
  return (
    <div className="space-y-6">
      <Tabs label={C('views')} activeTab={view} tabs={Object.entries(VIEWS).map(([id, [key]]) => ({ id, label: C(key) }))}
        onChange={(id) => { setView(id); keepInAddress('view', id === 'forecast' ? '' : id); }} />
      <div role="tabpanel" aria-label={C(label)} data-climate-view={view} className="space-y-6">
        {capability && <CapabilityStatus id={capability} withNote />}
        {view === 'forecast' && <ForecastView {...shared} />}
        {view === 'alerts' && <AlertsView {...shared} />}
        {view === 'review' && <ReviewView {...shared} />}
      </div>
    </div>
  );
}
