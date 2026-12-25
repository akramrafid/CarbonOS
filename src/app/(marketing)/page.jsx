import FlagshipHome from '../../components/marketing/home/FlagshipHome';
import { BRAND_TITLE, SOCIAL_IMAGE } from '../../config/brand';

const TITLE = BRAND_TITLE;
const DESCRIPTION =
  'Evidence-linked carbon accounting for Bangladesh industry and climate projects: documents reviewed by people, emissions calculated deterministically, every number traceable to its source.';

export const metadata = {
  title: { absolute: TITLE },
  description: DESCRIPTION,
  alternates: { canonical: '/' },
  openGraph: { title: TITLE, description: DESCRIPTION, url: '/', images: [SOCIAL_IMAGE] },
  twitter: { title: TITLE, description: DESCRIPTION },
};

export default function HomePage() {
  return <FlagshipHome />;
}
