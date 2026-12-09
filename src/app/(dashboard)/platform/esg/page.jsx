import { Suspense } from 'react';
import View from '@/views/platform/esg/EsgWorkspace';

// The workspace reads its section from the URL (useSearchParams), so it renders inside a Suspense boundary.
export default function Page() {
  return (
    <Suspense fallback={<p role="status" className="text-fg-secondary">Loading workspace…</p>}>
      <View />
    </Suspense>
  );
}
