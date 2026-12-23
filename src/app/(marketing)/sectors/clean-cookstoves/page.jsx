import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/sectors/clean-cookstoves');

export default function Page() {
  return <PublicPage page="sectors/clean-cookstoves" />;
}
