import PrototypeNotice from '@/components/layout/PrototypeNotice';
import { retiredSlugs } from '@/config/retiredRoutes';

// Only the retired addresses listed in config/retiredRoutes.js exist here; anything else is a 404.
export const dynamicParams = false;
export const generateStaticParams = () => retiredSlugs('/harvestguard/').map((slug) => ({ slug }));
export const metadata = { title: 'Page taken down', robots: { index: false } };

export default async function Page({ params }) {
  return <PrototypeNotice path={`/harvestguard/${(await params).slug}`} />;
}
