import View from '@/views/HowItWorks';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/how-it-works');

export default function Page() {
  return <View />;
}
