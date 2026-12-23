'use client';

import { useTranslation } from 'react-i18next';
import { LoadingState } from '../ui/States';

/** Shown while a view that only runs in the browser is downloading. */
export function PageSkeleton() {
  const { t } = useTranslation();
  return <LoadingState label={t('a11y.loadingWorkspace')} rows={6} />;
}

export default PageSkeleton;
