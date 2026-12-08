import FlagshipHome from '../../components/marketing/home/FlagshipHome';

const TITLE = 'CarbonOS | The Climate Intelligence Operating System';
const DESCRIPTION =
  'Evidence-linked carbon accounting for Bangladesh industry and climate projects: documents reviewed by people, emissions calculated deterministically, every number traceable to its source.';

export const metadata = {
  title: { absolute: TITLE },
  description: DESCRIPTION,
  alternates: { canonical: '/' },
  openGraph: { title: TITLE, description: DESCRIPTION, url: '/' },
  twitter: { title: TITLE, description: DESCRIPTION },
};

export default function HomePage() {
  return <FlagshipHome />;
}
