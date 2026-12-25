import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/company/privacy');

export default function Page() {
  return <PublicPage page="privacy" />;
}
