'use client';

// Carbon projects: what is stated about a project, what has evidence, who decided, and what is still missing before the next step.
// Nothing on these pages registers a project, issues a unit, or says that a project is eligible or verified.
import { useState } from 'react';
import dynamic from 'next/dynamic';
import { useSearchParams } from 'next/navigation';
import { CapabilityStatus } from '../../../../components/ui/CapabilityStatus';
import { LoadingState } from '../../../../components/ui/States';
import { Tabs } from '../../../../components/ui/Tabs';
import { keepInAddress } from '../ui';
import ProjectList from './ProjectList';
import { useCarbonTexts } from './texts';

const loading = () => <LoadingState rows={6} />;
const VIEWS = {
  projects: ProjectList,
  units: dynamic(() => import('./UnitsView'), { loading }),
  checks: dynamic(() => import('./ChecksView'), { loading }),
  prices: dynamic(() => import('./PricesView'), { loading }),
  reviews: dynamic(() => import('./InboxView'), { loading }),
  methods: dynamic(() => import('./CatalogueView'), { loading }),
};
const ProjectView = dynamic(() => import('./ProjectView'), { loading });
const WHOLE = ['prices', 'reviews']; // about the whole organisation

export default function CarbonPanel({ can, me, isDemo, facilities }) {
  const { C } = useCarbonTexts();
  const asked = useSearchParams();
  const [view, setView] = useState(Object.hasOwn(VIEWS, asked.get('view') || '') ? asked.get('view') : 'projects');
  const [project, setProject] = useState(asked.get('project') || '');
  const views = Object.keys(VIEWS).filter((id) => !can.facilityOnly || !WHOLE.includes(id));
  const current = views.includes(view) ? view : 'projects';
  const show = (id) => { setView(id); setProject(''); keepInAddress('view', id === 'projects' ? '' : id); keepInAddress('project', ''); keepInAddress('part', ''); };
  const open = (id, part = '') => { setView('projects'); setProject(id); keepInAddress('view', ''); keepInAddress('project', id); keepInAddress('part', part); };
  const View = VIEWS[current];
  const shared = { can, me, isDemo, facilities, onOpen: open };
  return (
    <div className="space-y-6" data-carbon>
      <CapabilityStatus id="carbon_projects" withNote />
      <Tabs label={C('views')} activeTab={current} onChange={show} tabs={views.map((id) => ({ id, label: C(`view.${id}`) }))} />
      <div role="tabpanel" aria-label={C(`view.${current}`)} data-carbon-view={project ? 'project' : current}>
        {project && current === 'projects' ? <ProjectView key={project} id={project} onBack={() => show('projects')} {...shared} /> : <View {...shared} />}
      </div>
      <div className="space-y-1 border-t border-border-subtle pt-4 text-caption text-fg-secondary">
        <p data-carbon-notice>{C('notice')}</p>
        {can.facilityOnly && <p>{C('limited')}</p>}
      </div>
    </div>);
}
