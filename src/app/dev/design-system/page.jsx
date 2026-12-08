import { notFound } from 'next/navigation';
import DashboardLayout from '@/components/layout/DashboardLayout';
import DesignSystemShowcase from '@/views/dev/DesignSystemShowcase';

export const dynamic = 'force-dynamic';

export const metadata = {
  title: 'Design System Showcase (Development Only) | CarbonOS',
  description: 'Internal development reference for CarbonOS tokens, typography, components, and motion primitives.',
  robots: { index: false, follow: false },
};

export default function DesignSystemShowcasePage() {
  if (process.env.NODE_ENV === 'production') {
    notFound();
  }
  return (
    <DashboardLayout>
      <DesignSystemShowcase />
    </DashboardLayout>
  );
}
