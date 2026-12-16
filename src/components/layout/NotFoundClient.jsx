'use client';

import dynamic from 'next/dynamic';

// Load MarketingLayout (Navbar + header.css + Footer) and NotFound only when an actual 404 renders,
// instead of shipping marketing header JS/CSS inside the global NotFoundBoundary of every dashboard route.
const MarketingLayout = dynamic(() => import('./MarketingLayout'), { ssr: false });
const NotFound = dynamic(() => import('../../views/NotFound'), { ssr: false });

export default function NotFoundClient() {
  return (
    <MarketingLayout>
      <NotFound />
    </MarketingLayout>
  );
}
