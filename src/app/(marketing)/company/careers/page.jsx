import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/company/careers');

export default function Page() {
  return <PublicPage page="careers" />;
}
