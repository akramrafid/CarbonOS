import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/sectors/rice-methane');

export default function Page() {
  return <PublicPage page="sectors/rice-methane" />;
}
