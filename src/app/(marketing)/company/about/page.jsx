import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/company/about');

export default function Page() {
  return <PublicPage page="about" />;
}
