'use client';

import dynamic from 'next/dynamic';
import PageSkeleton from '@/components/layout/PageSkeleton';

const View = dynamic(() => import('@/views/platform/MRVDashboard'), {
  ssr: false,
  loading: () => <PageSkeleton mode="dashboard" />,
});

export default function Page() {
  return <View />;
}
