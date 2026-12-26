'use client';

// One project. The parts stand at the side on a wide screen and in one list to choose from on a small one.
import { useState } from 'react';
import dynamic from 'next/dynamic';
import { useSearchParams } from 'next/navigation';
import { LoadingState } from '../../../../components/ui/States';
import { Button, Loading, Select, keepInAddress, useEsgData } from '../ui';
import OverviewPart from './OverviewPart';
import { Chip, Tag } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const loading = () => <LoadingState rows={6} />;
const PARTS = {
  overview: OverviewPart,
  place: dynamic(() => import('./PlacePart'), { loading }),
  method: dynamic(() => import('./MethodPart'), { loading }),
  case: dynamic(() => import('./CasePart'), { loading }),
  risk: dynamic(() => import('./RiskPart'), { loading }),
  evidence: dynamic(() => import('./EvidencePart'), { loading }),
  monitoring: dynamic(() => import('./MonitoringPart'), { loading }),
  review: dynamic(() => import('./ReviewPart'), { loading }),
  outside: dynamic(() => import('./OutsidePart'), { loading }),
  units: dynamic(() => import('./UnitsView'), { loading }),
  whatif: dynamic(() => import('./WhatIfPart'), { loading }),
  history: dynamic(() => import('./HistoryPart'), { loading }),
};
const WHOLE = ['outside', 'whatif']; // closed to people who work at single facilities

export default function ProjectView({ id, onBack, ...shared }) {
  const { C } = useCarbonTexts();
  const asked = useSearchParams().get('part') || '';
  const state = useEsgData(`${CARBON}/projects/${id}`);
  const [part, setPart] = useState(asked);
  const parts = Object.keys(PARTS).filter((p) => !shared.can.facilityOnly || !WHOLE.includes(p));
  const current = parts.includes(part) ? part : 'overview';
  const go = (p) => { setPart(p); keepInAddress('part', p === 'overview' ? '' : p); };
  const Part = PARTS[current];
  const p = state.data;
  return (
    <div className="space-y-6">
      <Button variant="link" onClick={onBack}>{C('back')}</Button>
      <Loading state={state}>{p && (
        <>
          <header className="space-y-2" data-project-open={p.id} data-stage={p.stage}>
            <h2 className="break-words text-h2 font-bold text-fg-primary">{p.project.title}</h2>
            <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-ui text-fg-secondary">{p.demonstration && <Tag data-example>{C('example')}</Tag>}<Chip group="stage" value={p.stage} /><span>{C(`category.${p.category}`)}</span></p>
            {p.demonstration && <p className="text-ui text-fg-secondary">{C('demo')}</p>}
          </header>
          <div className="lg:grid lg:grid-cols-[13rem_minmax(0,1fr)] lg:gap-10">
            <nav aria-label={C('parts')} className="mb-6 lg:mb-0">
              <div className="lg:hidden"><Select label={C('parts')} value={current} onChange={(e) => go(e.target.value)} options={parts.map((x) => [x, C(`part.${x}`)])} /></div>
              <ul className="hidden lg:sticky lg:top-24 lg:block">
                {parts.map((x) => (
                  <li key={x}><button type="button" aria-current={x === current ? 'page' : undefined} onClick={() => go(x)} data-part={x}
                    className={`min-h-[36px] w-full border-l-2 px-3 text-left text-ui transition-colors duration-micro ${x === current ? 'border-accent font-semibold text-fg-primary' : 'border-border-subtle text-fg-secondary hover:text-fg-primary'}`}>{C(`part.${x}`)}</button></li>))}
              </ul>
            </nav>
            <div className="min-w-0 space-y-8" data-project-part={current}><Part key={current} project={p} reload={state.reload} go={go} {...shared} /></div>
          </div>
        </>)}</Loading>
    </div>);
}
