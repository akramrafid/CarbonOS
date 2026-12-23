import View from '@/views/company/APIDocs';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/company/api-docs');

export default function Page() {
  return <View />;
}
