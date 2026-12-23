import SolutionsView from '../../../components/marketing/solutions/SolutionsView';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/solutions',
  'CarbonOS workflows for Bangladesh RMG and textiles, manufacturing, climate and carbon project developers, and agricultural organisations, with what works today and what does not.');

export default function SolutionsPage() {
  return <SolutionsView />;
}
