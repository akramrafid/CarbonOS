'use client';

import dynamic from 'next/dynamic';

// Loaded only when an address does not exist, not with every page of the workspace. Frame and content come in one step:
// apart, the footer was sometimes drawn first and then jumped down.
const NotFoundPage = dynamic(() => Promise.all([import('./MarketingLayout'), import('../../views/NotFound')])
  .then(([{ default: Layout }, { default: NotFound }]) => ({ default: () => <Layout><NotFound /></Layout> })), { ssr: false });

export default function NotFoundClient() {
  return <NotFoundPage />;
}
