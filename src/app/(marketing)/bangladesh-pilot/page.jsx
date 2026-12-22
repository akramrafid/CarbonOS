import PilotProposal from '@/components/marketing/pilot/PilotProposal';

const TITLE = 'A pilot for Bangladesh: our proposal';
const DESCRIPTION = 'A proposal to test CarbonOS with a few factories. No government body has approved, funded or adopted it.';

export const metadata = {
  title: TITLE,
  description: DESCRIPTION,
  alternates: { canonical: '/bangladesh-pilot' },
  openGraph: { title: `${TITLE} | CarbonOS`, description: DESCRIPTION, url: '/bangladesh-pilot' },
};

export default function Page() {
  return <PilotProposal />;
}
