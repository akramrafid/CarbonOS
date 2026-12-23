import View from '@/views/Forbidden';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/forbidden');

export default function Page() {
  return <View />;
}
