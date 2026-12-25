import PilotRequest from '../../../components/marketing/pilot/PilotRequest';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/pilot',
  'Scope a CarbonOS pilot for one facility or project: your own documents, a reviewed inventory and a written list of gaps. This page prepares a brief locally and sends nothing.');

export default function PilotPage() {
  return <PilotRequest />;
}
