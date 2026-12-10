import { Suspense } from 'react';
import View from '@/views/platform/esg/EsgWorkspace';

// Legacy URL for the accounting workspace; same view and section handling as /platform/esg.
export default function Page() {
  return (
    <Suspense fallback={<p role="status" className="text-fg-secondary">Loading workspace…</p>}>
      <View />
    </Suspense>
  );
}
