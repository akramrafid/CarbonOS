import { pageMetadata } from '@/lib/pageMetadata';
import PrototypeNotice from '@/components/layout/PrototypeNotice';
import { retiredSlugs } from '@/config/retiredRoutes';

// Only the retired addresses listed in config/retiredRoutes.js exist here; anything else is a 404.
export const dynamicParams = false;
export const generateStaticParams = () => retiredSlugs('/harvestguard/').map((slug) => ({ slug }));
export const generateMetadata = pageMetadata('retired');

export default async function Page({ params }) {
  return <PrototypeNotice path={`/harvestguard/${(await params).slug}`} />;
}
