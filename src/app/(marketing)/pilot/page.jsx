import PilotRequest from '../../../components/marketing/pilot/PilotRequest';

const TITLE = 'Request a Pilot';
const DESCRIPTION =
  'Scope a CarbonOS pilot for one facility or project: your own documents, a reviewed inventory and a written list of gaps. This page prepares a brief locally and sends nothing.';

export const metadata = {
  title: TITLE,
  description: DESCRIPTION,
  alternates: { canonical: '/pilot' },
  openGraph: { title: `${TITLE} | CarbonOS`, description: DESCRIPTION, url: '/pilot' },
};

export default function PilotPage() {
  return <PilotRequest />;
}
