import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { PAGE_TRANSITION_TIMING } from '../../lib/motion';

/**
 * PageSkeleton: shown while a workspace view that only runs in the browser is downloading.
 * Delayed by 150ms so a fast download never flashes a placeholder.
 */
export function PageSkeleton({ immediate = false }) {
  const { t } = useTranslation();
  const [show, setShow] = useState(immediate);

  useEffect(() => {
    if (immediate) return undefined;
    const timer = setTimeout(() => {
      setShow(true);
    }, PAGE_TRANSITION_TIMING.progressDelayMs);
    return () => clearTimeout(timer);
  }, [immediate]);

  if (!show) {
    return <div className="min-h-[60dvh] w-full" aria-busy="true" />;
  }

  return (
    <div
      role="status"
      aria-live="polite"
      aria-busy="true"
      aria-label={t('a11y.loadingWorkspace')}
      className="w-full space-y-6 animate-pulse motion-reduce:animate-none"
    >
      {/* PageHeader Skeleton */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border-subtle">
        <div className="space-y-2">
          <div className="h-4 w-24 rounded bg-bg-elevated" />
          <div className="h-8 w-64 rounded-xl bg-bg-elevated" />
          <div className="h-4 w-80 max-w-full rounded bg-bg-surface" />
        </div>
        <div className="h-10 w-36 rounded-xl bg-bg-elevated shrink-0" />
      </div>

      {/* 4 KPI StatCards Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[0, 1, 2, 3].map((idx) => (
          <div
            key={idx}
            className="h-28 rounded-2xl bg-bg-surface border border-border-subtle p-4 flex flex-col justify-between"
          >
            <div className="h-3 w-24 rounded bg-bg-elevated" />
            <div className="h-7 w-32 rounded-lg bg-bg-elevated" />
            <div className="h-3 w-20 rounded bg-bg-elevated" />
          </div>
        ))}
      </div>

      {/* Primary Workspace Content Panels */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 h-80 rounded-2xl bg-bg-surface border border-border-subtle p-6 space-y-4">
          <div className="h-5 w-48 rounded bg-bg-elevated" />
          <div className="h-56 w-full rounded-xl bg-bg-elevated/60" />
        </div>
        <div className="h-80 rounded-2xl bg-bg-surface border border-border-subtle p-6 space-y-4">
          <div className="h-5 w-36 rounded bg-bg-elevated" />
          <div className="space-y-3">
            <div className="h-12 w-full rounded-xl bg-bg-elevated/60" />
            <div className="h-12 w-full rounded-xl bg-bg-elevated/60" />
            <div className="h-12 w-full rounded-xl bg-bg-elevated/60" />
          </div>
        </div>
      </div>
    </div>
  );
}

export default PageSkeleton;

