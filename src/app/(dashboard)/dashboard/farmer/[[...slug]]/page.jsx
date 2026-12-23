import { pageMetadata } from '@/lib/pageMetadata';
import PrototypeNotice from '@/components/layout/PrototypeNotice';

export const dynamicParams = false;
export const generateStaticParams = () => [{ slug: [] }, { slug: ['earnings'] }];
export const generateMetadata = pageMetadata('retired');

export default function Page() {
  return <PrototypeNotice path="/dashboard/farmer" />;
}
