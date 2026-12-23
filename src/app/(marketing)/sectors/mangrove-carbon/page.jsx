import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/sectors/mangrove-carbon');

export default function Page() {
  return <PublicPage page="sectors/mangrove-carbon" />;
}
