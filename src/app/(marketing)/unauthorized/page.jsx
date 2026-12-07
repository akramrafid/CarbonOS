import React, { Suspense } from 'react';
import View from '@/views/Forbidden';

export default function Page() {
  return (
    <Suspense fallback={null}>
      <View />
    </Suspense>
  );
}
