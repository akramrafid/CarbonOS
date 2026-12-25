'use client';

// Industrial monitoring: what the meters of a facility counted, how far that can be used, and what needs a look.
// Facility, meter and days are chosen once and hold for every view. Nothing on these pages changes a reading or a machine.
import { Suspense, useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { useSearchParams } from 'next/navigation';
import { CapabilityStatus } from '../../../../components/ui/CapabilityStatus';
import { DateRangePicker } from '../../../../components/ui/Fields';
import { LoadingState } from '../../../../components/ui/States';
import { Tabs } from '../../../../components/ui/Tabs';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Loading, Notice, Panel, Select, keepInAddress, useAction, useEsgData } from '../ui';
import { MOST_DAYS, addDays, daysIn, lastDays, localDay, openCount, tree, validRange } from './monitoringModel';
import { Simulated } from './parts';
import { METERS, useMonitoringTexts } from './texts';

const loading = () => <LoadingState rows={6} />;
const SiteView = dynamic(() => import('./SiteView'), { loading });
const PointView = dynamic(() => import('./PointView'), { loading });
const DevicesView = dynamic(() => import('./DevicesView'), { loading });
const IncidentsView = dynamic(() => import('./IncidentsView'), { loading });
const CompareView = dynamic(() => import('./CompareView'), { loading });
// Drawn once by the server as nothing at all, so that it names the script of the open view in the page: the script then comes with
// the others and not after the first answer of the service (0.5 s on a phone).
const nothing = () => ({ default: () => null });
const EARLY = {
  site: dynamic(() => import('./SiteView').then(nothing)), meter: dynamic(() => import('./PointView').then(nothing)), devices: dynamic(() => import('./DevicesView').then(nothing)),
  incidents: dynamic(() => import('./IncidentsView').then(nothing)), compare: dynamic(() => import('./CompareView').then(nothing)),
};
const VIEWS = ['site', 'meter', 'devices', 'incidents', 'compare'];
const viewIn = (address) => (VIEWS.includes(address.get('view')) ? address.get('view') : 'site');
const PRESETS = [1, 2, 7, 28];
const AGAIN_EVERY = 60_000;

export function Opening() {
  const View = EARLY[viewIn(useSearchParams())];
  return <Suspense fallback={null}><View /></Suspense>;
}

export default function MonitoringPanel({ can, me, isDemo }) {
  const { M, when } = useMonitoringTexts();
  const asked = useSearchParams();
  const overview = useEsgData(`${METERS}/overview`);
  const [view, setView] = useState(viewIn(asked));
  const [facilityId, setFacilityId] = useState(asked.get('facility') || '');
  const [pointId, setPointId] = useState(asked.get('meter') || '');
  const [subject, setSubject] = useState(''); // whose incidents are shown
  const [own, setOwn] = useState(() => { const r = { start: asked.get('from'), end: asked.get('to') }; return validRange(r) ? r : null; });
  const [days, setDays] = useState(7);
  const { reload } = overview;
  useEffect(() => { // the page asks again while somebody looks at it
    const timer = setInterval(() => { if (document.visibilityState === 'visible') reload(); }, AGAIN_EVERY);
    return () => clearInterval(timer);
  }, [reload]);
  const data = overview.data;
  const facilities = data?.facilities || [];
  const withMeters = facilities.find((f) => data.points.some((p) => p.facility_id === f.id));
  const facility = facilities.find((f) => f.id === facilityId) || withMeters || facilities[0];
  const zone = facility?.time_zone || 'UTC';
  const today = data ? localDay(data.now, zone) : '';
  const range = own || (data && lastDays(days, data.now, zone));
  const points = tree((data?.points || []).filter((p) => p.facility_id === facility?.id));
  const devices = (data?.devices || []).filter((d) => d.facility_id === facility?.id);
  const point = points.find((p) => p.id === pointId) || points[0];
  const openAt = (id) => [...(data?.points || []), ...(data?.devices || [])].filter((x) => x.facility_id === id).reduce((sum, x) => sum + openCount(x.incidents), 0);
  const open = openAt(facility?.id);
  const others = facilities.filter((f) => f.id !== facility?.id && openAt(f.id));
  const show = (id) => { setView(id); keepInAddress('view', id === 'site' ? '' : id); };
  const showIncidents = (id) => { setSubject(id); show('incidents'); };
  const chooseFacility = (id) => { setFacilityId(id); setPointId(''); setSubject(''); keepInAddress('facility', id); keepInAddress('meter', ''); };
  const choosePoint = (id, to = 'meter') => { setPointId(id); keepInAddress('meter', id); if (to) show(to); };
  const chooseRange = (next) => { setOwn(next); keepInAddress('from', next?.start); keepInAddress('to', next?.end); };
  const choosePreset = (value) => { if (value === 'own') { chooseRange(range); return; } setDays(Number(value)); chooseRange(null); };
  const shared = { facility, zone, range, points, devices, can, me, reload, now: data?.now, choosePoint, chooseRange, show, showIncidents, subject };
  const hasRange = view !== 'devices' && view !== 'incidents';

  return (
    <div className="space-y-6">
      <CapabilityStatus id="industrial_meters" withNote />
      <Loading tall state={overview}>{data && (!facility ? <p className="text-ui text-fg-secondary">{M('noFacility')}</p> : (
        <>
          <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4 border-y border-border-subtle py-4" data-monitoring-head>
            <div className="flex min-w-0 flex-1 flex-wrap items-end gap-x-4 gap-y-3">
              <div className="w-full sm:w-72"><Select label={M('facility')} value={facility.id} onChange={(e) => chooseFacility(e.target.value)} options={facilities.map((f) => [f.id, openAt(f.id) ? `${f.name} · ${M('openIncidents', { count: openAt(f.id) })}` : f.name])} /></div>
              {hasRange && points.length > 0 && <div className="w-full sm:w-44"><Select label={M('period')} value={own ? 'own' : days} onChange={(e) => choosePreset(e.target.value)} options={[...PRESETS.map((d) => [d, d === 1 ? M('today') : M('lastDays', { count: d })]), ['own', M('ownDays')]]} /></div>}
              {hasRange && own && <div className="w-full sm:w-80"><OwnDays key={`${own.start}${own.end}`} range={own} today={today} onChange={chooseRange} /></div>}
            </div>
            <div className="space-y-1 text-caption text-fg-secondary">
              <p data-asked-at>{M('askedAt', { at: when(data.now, zone, 'time') })}</p>
              <p>{M('clocks', { zone: zone.replace('_', ' ') })}</p>
            </div>
          </div>
          {points.some((p) => p.simulated) && <p role="note" data-simulated-notice className="flex items-baseline gap-x-3 text-ui text-fg-secondary"><Simulated /><span>{M('simulatedNote')}</span></p>}
          {others.length > 0 && <p className="flex flex-wrap items-baseline gap-x-4 gap-y-1 text-ui text-fg-secondary" data-other-facilities>{M('alsoOpen')}{others.slice(0, 5).map((f) => <Button key={f.id} variant="link" className="!min-h-0" onClick={() => chooseFacility(f.id)}>{f.name} ({openAt(f.id)})</Button>)}</p>}
          <Tabs label={M('views')} activeTab={view} onChange={(id) => { setSubject(''); show(id); }} tabs={VIEWS.map((id) => ({ id, label: id === 'incidents' && open ? M('view.incidentsCount', { count: open }) : M(`view.${id}`) }))} />
          <div role="tabpanel" aria-label={M(`view.${view}`)} data-monitoring-view={view} key={`${view}-${facility.id}`}>
            {points.length === 0 && ['site', 'meter', 'compare'].includes(view) ? <NothingYet {...{ facility, can, isDemo, reload, show }} /> : (
              <>
                {view === 'site' && <SiteView {...shared} />}
                {view === 'meter' && <PointView key={point.id} {...shared} point={point} />}
                {view === 'devices' && <DevicesView {...shared} isDemo={isDemo} />}
                {view === 'incidents' && <IncidentsView {...shared} />}
                {view === 'compare' && <CompareView {...shared} />}
              </>)}
          </div>
          <p className="border-t border-border-subtle pt-4 text-caption text-fg-secondary" data-monitoring-notice>{M('notice')}</p>
        </>))}</Loading>
    </div>
  );
}

/** Two days that count only once they fit: at most 93 days, none in the future. */
function OwnDays({ range, today, onChange }) {
  const { M } = useMonitoringTexts();
  const [draft, setDraft] = useState(range);
  const change = (next) => { setDraft(next); if (validRange(next)) onChange(next); };
  return (
    <div>
      <DateRangePicker startLabel={M('from')} endLabel={M('to')} start={draft.start} end={draft.end} min={addDays(today, -3650)} max={today} onChange={change} />
      {!validRange(draft) && <p role="alert" className="mt-1 text-caption text-status-danger">{M(daysIn(draft) > MOST_DAYS ? 'tooLong' : 'notADay', { days: MOST_DAYS })}</p>}
    </div>
  );
}

function NothingYet({ facility, can, isDemo, reload, show }) {
  const { M } = useMonitoringTexts();
  const action = useAction();
  const load = async () => { if (await action.run(() => esgSend('POST', `${METERS}/simulation`, { facility_id: facility.id }))) reload(); };
  return (
    <Panel title={M('empty.title')} description={M('empty.body')} data-nothing-yet>
      {isDemo && <p className="max-w-prose text-ui text-fg-secondary">{M('empty.simulation')}</p>}
      <div className="flex flex-wrap gap-3">
        {isDemo && can.write && <Button variant="primary" loading={action.busy} onClick={load} data-load-simulation>{M('empty.load')}</Button>}
        {can.write && <Button onClick={() => show('devices')}>{M('empty.register')}</Button>}
      </div>
      {!can.write && <p className="text-ui text-fg-secondary">{M('empty.readOnly')}</p>}
      <Notice error={action.error} />
    </Panel>
  );
}
