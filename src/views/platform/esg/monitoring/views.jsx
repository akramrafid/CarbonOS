'use client';

// The five views of Industrial Monitoring, each a script of its own. EarlyView starts the script of the open view with the page,
// and MonitoringPanel then uses the same component: it is there at once. With two components, React would show a placeholder
// again and keep it for 0.3 s, although everything had arrived. The build names in the page only what the workspace refers to
// directly, therefore WorkspaceSection.jsx uses this file and not the panel.
import dynamic from 'next/dynamic';
import { useSearchParams } from 'next/navigation';
import { LoadingState } from '../../../../components/ui/States';

const loading = () => <LoadingState rows={6} />;
const quiet = ({ default: View }) => ({ default: ({ early, ...props }) => (early ? null : <View {...props} />) });
export const VIEWS = {
  site: dynamic(() => import('./SiteView').then(quiet), { loading }),
  meter: dynamic(() => import('./PointView').then(quiet), { loading }),
  devices: dynamic(() => import('./DevicesView').then(quiet), { loading }),
  incidents: dynamic(() => import('./IncidentsView').then(quiet), { loading }),
  compare: dynamic(() => import('./CompareView').then(quiet), { loading }),
};
export const viewIn = (address) => (Object.hasOwn(VIEWS, address.get('view') || '') ? address.get('view') : 'site');

export default function EarlyView() {
  const View = VIEWS[viewIn(useSearchParams())];
  return <div hidden><View early /></div>;
}
