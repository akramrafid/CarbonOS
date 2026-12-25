import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/sectors/solar-irrigation');

export default function Page() {
  return <PublicPage page="sectors/solar-irrigation" />;
}
