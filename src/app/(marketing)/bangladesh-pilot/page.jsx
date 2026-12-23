import PilotProposal from '@/components/marketing/pilot/PilotProposal';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/bangladesh-pilot',
  'A proposal to test CarbonOS with a few factories. No government body has approved, funded or adopted it.');

export default function Page() {
  return <PilotProposal />;
}
