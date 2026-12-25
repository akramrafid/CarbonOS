import View from '@/views/platform/CarbonMonitoring';
import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/carbon-monitoring');

export default function Page() {
  return <View />;
}
