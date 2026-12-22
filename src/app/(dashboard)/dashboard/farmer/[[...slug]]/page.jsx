import PrototypeNotice from '@/components/layout/PrototypeNotice';

export const dynamicParams = false;
export const generateStaticParams = () => [{ slug: [] }, { slug: ['earnings'] }];
export const metadata = { title: 'Page taken down', robots: { index: false } };

export default function Page() {
  return <PrototypeNotice path="/dashboard/farmer" />;
}
