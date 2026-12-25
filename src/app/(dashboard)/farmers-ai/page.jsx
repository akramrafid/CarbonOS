import CropCheck from '@/views/farmers-ai/CropCheck';

import { pageMetadata } from '@/lib/pageMetadata';

export const generateMetadata = pageMetadata('/farmers-ai');

export default function Page() {
  return <CropCheck />;
}
