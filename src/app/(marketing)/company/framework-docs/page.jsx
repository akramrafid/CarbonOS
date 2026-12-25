import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/company/framework-docs');

export default function Page() {
  return <PublicPage page="frameworks" />;
}
