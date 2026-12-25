import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/sectors/waste-to-energy');

export default function Page() {
  return <PublicPage page="sectors/waste-to-energy" />;
}
