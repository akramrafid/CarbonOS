'use client';

import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { WifiOff } from '@/components/ui/icons';

/** Says that the browser has no network. It promises nothing about what still works: each page states its own data. */
export function OfflineBanner() {
  const { t } = useTranslation();
  const [isOffline, setIsOffline] = useState(false);

  useEffect(() => {
    const sync = () => setIsOffline(navigator.onLine === false);
    sync();
    window.addEventListener('online', sync);
    window.addEventListener('offline', sync);
    return () => {
      window.removeEventListener('online', sync);
      window.removeEventListener('offline', sync);
    };
  }, []);

  if (!isOffline) return null;
  return (
    <div role="status" data-offline-banner className="z-[99] w-full border-b border-status-warning/40 bg-bg-surface px-4 py-2 text-ui text-fg-primary">
      <p className="mx-auto flex max-w-7xl items-center gap-2.5">
        <WifiOff size={16} aria-hidden="true" className="shrink-0 text-status-warning" />
        <span>{t('nav.offlineNotice')}</span>
      </p>
    </div>
  );
}

export default OfflineBanner;
