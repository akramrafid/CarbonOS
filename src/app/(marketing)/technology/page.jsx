import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/technology');

export default function Page() {
  return <PublicPage page="technology" />;
}
