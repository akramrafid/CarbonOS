import PublicPage from '@/components/marketing/PublicPage';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/sectors/brick-kilns');

export default function Page() {
  return <PublicPage page="sectors/brick-kilns" />;
}
