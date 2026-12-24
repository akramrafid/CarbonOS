'use client';

// CarbonOS Decarbonization Studio. Left: measures and limits. Centre: what the best plan does, and what more money would
// bring. Right: what it rests on. Below: the plan in detail. Every figure is the service's answer to the inputs on this
// page; nothing here changes the ledger.
import { useMemo, useState } from 'react';
import { CapabilityStatus } from '../../../../components/ui/CapabilityStatus';
import { Tabs } from '../../../../components/ui/Tabs';
import { Loading, keepInAddress, useEsgData } from '../ui';
import { useSearchParams } from 'next/navigation';
import { API, addMeasure, unitsOf, updateMeasure, updateSite } from './studioModel';
import { usePlan, useSensitivity } from './useStudio';
import { describeKind, useStudioTexts } from './texts';
import { LimitsPane, MeasuresPane } from './InputPanes';
import Outcome from './Outcome';
import BasisPane from './BasisPane';
import { AssumptionsDrawer, EconomyDrawer, LibraryDrawer, MeasureDrawer, SiteDrawer } from './Drawers';
import { CurveView, PortfolioView, YearsView } from './PlanViews';
import WhatIfView from './WhatIfView';
import VersionsView from './VersionsView';

const PANES = ['measures', 'limits', 'result', 'basis'];
const VIEWS = ['portfolio', 'curve', 'years', 'whatif', 'versions'];

export default function StudioPanel({ me, can }) {
  const { S } = useStudioTexts();
  const context = useEsgData(`${API}/context`);
  return (
    <div className="space-y-5" data-studio>
      <CapabilityStatus id="decarbonization_plans" withNote />
      <Loading state={context} tall>{context.data && <Studio context={context.data} me={me} can={can} />}</Loading>
      {context.loading && !context.data && <p className="sr-only" role="status">{S('loading')}</p>}
    </div>
  );
}

function Studio({ context, me, can }) {
  const asked = useSearchParams().get('view');
  const [inputs, setInputs] = useState(context.inputs);
  const [opened, setOpened] = useState(null); // the saved version these inputs came from
  const [pane, setPane] = useState('result');
  const [view, setView] = useState(VIEWS.includes(asked) ? asked : 'portfolio');
  const [drawer, setDrawer] = useState(null);
  const plan = usePlan(inputs);
  const calculated = plan.fresh && plan.result?.status === 'OPTIMAL';
  const cases = useSensitivity(inputs, calculated);

  const library = useMemo(() => Object.fromEntries(context.library.measures.map((m) => [m.id, m])), [context]);
  const sites = context.baseline?.sites || [];
  const facilities = Object.fromEntries(sites.map((s) => [s.id, s.name]));
  const { S, language } = useStudioTexts();
  const measures = Object.fromEntries(inputs.measures.map((m) => {
    const twins = inputs.measures.filter((o) => o.kind === m.kind);
    const base = describeKind(library[m.kind], m.kind, language).name;
    // The same measure at two facilities, or twice at one, needs a longer name.
    return [m.id, twins.length < 2 ? base : `${base}, ${twins.filter((o) => o.facility_id === m.facility_id).length > 1 ? m.id : facilities[m.facility_id] || m.facility_id}`];
  }));
  const texts = { library, currency: inputs.currency, facilities, measures, units: unitsOf(context.library, context.economy) };
  const shared = { inputs, setInputs, plan, cases, context, library, sites, texts, open: setDrawer };
  const measure = drawer?.measure && (inputs.measures.find((m) => m.id === drawer.measure) || drawer.fresh);
  const close = () => setDrawer(null);
  const show = (id) => { setView(id); keepInAddress('view', id === 'portfolio' ? '' : id); };
  const hide = (id) => (pane === id ? '' : 'max-xl:hidden');

  return (
    <>
      <Tabs className="xl:hidden" label={S('panes.label')} activeTab={pane} onChange={setPane} tabs={PANES.map((id) => ({ id, label: S(`panes.${id}`) }))} />
      <div className="xl:grid xl:grid-cols-[16.5rem_minmax(0,1fr)_16.5rem] xl:gap-8">
        <div className="min-w-0 xl:space-y-8">
          <div className={hide('limits')} data-pane="limits"><LimitsPane {...shared} periods={context.periods} /></div>
          <div className={hide('measures')} data-pane="measures"><MeasuresPane {...shared} /></div>
        </div>
        <div className={`min-w-0 ${hide('result')}`} data-pane="result"><Outcome {...shared} /></div>
        <div className={`min-w-0 ${hide('basis')}`} data-pane="basis"><BasisPane {...shared} /></div>
      </div>
      <div className={`space-y-6 border-t border-border-subtle pt-6 ${hide('result')}`}>
        <Tabs label={S('views.label')} activeTab={view} onChange={show} tabs={VIEWS.map((id) => ({ id, label: S(`views.${id}`) }))} />
        <div role="tabpanel" aria-label={S(`views.${view}`)} data-studio-view={view} aria-busy={!plan.fresh} className={view === 'versions' || plan.fresh ? '' : 'opacity-50 transition-opacity duration-micro'}>
          {view === 'versions' ? <VersionsView {...shared} me={me} can={can} opened={opened} setOpened={setOpened} />
            : plan.result?.portfolio && (
              view === 'portfolio' ? <PortfolioView {...shared} /> : view === 'curve' ? <CurveView {...shared} /> : view === 'years' ? <YearsView {...shared} /> : <WhatIfView {...shared} />)}
        </div>
      </div>

      {measure && (
        <MeasureDrawer key={measure.id} {...shared} measure={measure} isNew={Boolean(drawer.fresh)} onClose={close}
          onApply={(patch) => { setInputs((i) => (drawer.fresh ? { ...i, measures: [...i.measures, { ...drawer.fresh, ...patch }] } : updateMeasure(i, measure.id, patch))); close(); }}
          onRemove={() => { setInputs((i) => ({ ...i, measures: i.measures.filter((m) => m.id !== measure.id) })); close(); }} />)}
      {drawer?.site && <SiteDrawer {...shared} site={sites.find((s) => s.id === drawer.site)} onClose={close} onApply={(values) => { setInputs((i) => updateSite(i, drawer.site, values)); close(); }} />}
      {drawer?.economy && <EconomyDrawer {...shared} onClose={close} onApply={(patch) => { setInputs((i) => ({ ...i, ...patch })); close(); }} />}
      {drawer?.library && <LibraryDrawer {...shared} onClose={close} onPick={(kind, facility) => { const fresh = addMeasure(inputs, kind, facility); setDrawer({ measure: fresh.id, fresh }); }} />}
      {drawer?.assumptions && <AssumptionsDrawer {...shared} onClose={close} />}
    </>
  );
}
