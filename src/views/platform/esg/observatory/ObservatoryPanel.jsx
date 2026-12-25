'use client';

// CarbonOS Earth Observatory: genuine images of a site, what changed in them, records from the ground, and the steps that
// are still missing. The site and the view are in the address, so both can be linked.
import { useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { useSearchParams } from 'next/navigation';
import { CapabilityStatus } from '../../../../components/ui/CapabilityStatus';
import { EmptyState, LoadingState } from '../../../../components/ui/States';
import { Tabs } from '../../../../components/ui/Tabs';
import { Button, Loading, Notice, Select, keepInAddress, useEsgData } from '../ui';
import AtlasView from './AtlasView';
import { StateChip } from './parts';
import { forgetPictures } from './usePicture';
import { GEO, hectares, useObservatoryTexts } from './texts';

const loading = () => <LoadingState rows={6} />;
const FieldView = dynamic(() => import('./FieldView'), { loading });
const EvidenceView = dynamic(() => import('./EvidenceView'), { loading });
const MethodsView = dynamic(() => import('./MethodsView'), { loading });
const SiteForm = dynamic(() => import('./SiteForm'), { loading });
const VIEWS = ['atlas', 'field', 'evidence', 'methods'];

export default function ObservatoryPanel({ can, me, org }) {
  const { G, siteName } = useObservatoryTexts();
  const asked = useSearchParams();
  const overview = useEsgData(`${GEO}/overview`);
  const [view, setView] = useState(VIEWS.includes(asked.get('view')) ? asked.get('view') : 'atlas');
  const [siteId, setSiteId] = useState(asked.get('site') || '');
  const [adding, setAdding] = useState(false);
  const [note, setNote] = useState(null);
  useEffect(() => forgetPictures, []);
  const sites = overview.data?.sites || [];
  const site = sites.find((s) => s.site_id === siteId) || sites[0];
  const show = (id) => { setView(id); setNote(null); keepInAddress('view', id === 'atlas' ? '' : id); };
  const choose = (id) => { setSiteId(id); setNote(null); keepInAddress('site', id); };
  const saved = async (id) => { setAdding(false); await overview.reload(); choose(id); show('atlas'); setNote(G('form.saved')); };
  const needsSite = view !== 'methods';
  return (
    <div className="space-y-6">
      <CapabilityStatus id="satellite_statistics" withNote />
      <Loading state={overview}>{overview.data && (adding ? <SiteForm overview={overview.data} onDone={saved} onCancel={() => setAdding(false)} /> : (
        <>
          <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
            {site ? (
              <div className="flex min-w-0 flex-wrap items-end gap-x-5 gap-y-2" data-site={site.site_id}>
                <div className="w-full sm:w-80"><Select label={G('site')} value={site.site_id} onChange={(e) => choose(e.target.value)} options={sites.map((s) => [s.site_id, siteName(s)])} /></div>
                <p className="pb-2 text-ui text-fg-secondary">{G('siteLine', { area: hectares(site.content.area_ha), eco: G(`ecosystem.${site.content.ecosystem}`) })}</p>
                <div className="flex items-center gap-2 pb-2 text-ui text-fg-secondary">{G('siteChecked')}: <StateChip value={site.state} /></div>
              </div>) : <p className="text-ui font-medium text-fg-primary">{G('noSite')}</p>}
            {can.write && <Button onClick={() => setAdding(true)}>{G('newSite')}</Button>}
          </div>
          <Notice message={note} />
          <Tabs label={G('views')} activeTab={view} onChange={show} tabs={VIEWS.map((id) => ({ id, label: G(`view.${id}`) }))} />
          <div role="tabpanel" aria-label={G(`view.${view}`)} data-observatory-view={view} key={`${view}-${site?.site_id}`}>
            {needsSite && !site && <EmptyState title={G('noSite')}>{G('noSiteNote')}</EmptyState>}
            {view === 'atlas' && site && (site.precise ? <AtlasView {...{ site, can, me }} overview={overview.data} onEvidence={() => show('evidence')} />
              : <EmptyState title={G('protectedSite')}><span data-protected>{G('protectedNote', { lat: site.content.centre[1], lon: site.content.centre[0] })}</span></EmptyState>)}
            {view === 'field' && site && <FieldView {...{ site, can, me, org }} overview={overview.data} />}
            {view === 'evidence' && site && <EvidenceView {...{ site, can, me }} />}
            {view === 'methods' && <MethodsView overview={overview.data} />}
          </div>
          <p className="border-t border-border-subtle pt-4 text-caption text-fg-secondary" data-observatory-notice>{G('notice')}{overview.data.data_origin === 'FICTIONAL_DEMONSTRATION' && ` ${G('demo')}`}</p>
        </>))}</Loading>
    </div>);
}
