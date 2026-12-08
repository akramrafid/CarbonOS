import SolutionsView from '../../../components/marketing/solutions/SolutionsView';

const TITLE = 'Solutions';
const DESCRIPTION =
  'CarbonOS workflows for Bangladesh RMG and textiles, manufacturing, climate and carbon project developers, and agricultural organisations, with what works today and what is planned.';

export const metadata = {
  title: TITLE,
  description: DESCRIPTION,
  alternates: { canonical: '/solutions' },
  openGraph: { title: `${TITLE} | CarbonOS`, description: DESCRIPTION, url: '/solutions' },
};

export default function SolutionsPage() {
  return <SolutionsView />;
}
