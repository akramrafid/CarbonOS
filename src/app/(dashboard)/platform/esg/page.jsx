import { Suspense } from 'react';
import { preconnect } from 'react-dom';
import View from '@/views/platform/esg/EsgWorkspace';

// The workspace reads its section from the URL (useSearchParams), so it renders inside a Suspense boundary.
export default function Page() {
  // The first workspace content waits on ESG API calls: open that connection while the scripts download.
  // Anonymous, because the API uses bearer tokens and fetch() sends no credentials cross-origin.
  if (process.env.NEXT_PUBLIC_FASTAPI_API_URL) preconnect(process.env.NEXT_PUBLIC_FASTAPI_API_URL, { crossOrigin: 'anonymous' });
  return (
    <Suspense fallback={<p role="status" className="text-fg-secondary">Loading workspace…</p>}>
      <View />
    </Suspense>
  );
}
