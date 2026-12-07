'use client';

import dynamic from 'next/dynamic';
import PageSkeleton from '@/components/layout/PageSkeleton';

const View = dynamic(() => import('@/components/farmers-ai/LocalRiskMap'), {
  ssr: false,
  loading: () => <PageSkeleton mode="dashboard" />,
});

export default function Page() {
  return <View />;
}
