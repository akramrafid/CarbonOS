import PublicPage from '@/components/marketing/PublicPage';

export const metadata = { title: 'About', alternates: { canonical: '/company/about' } };

export default function Page() {
  return <PublicPage page="about" />;
}
