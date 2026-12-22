'use client';

import React from 'react';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import StatusPage from '../components/layout/StatusPage';

export default function NotFound() {
  const pathname = usePathname() || '/404';
  const { i18n } = useTranslation();
  const isBn = Boolean(i18n.language?.startsWith('bn'));
  return (
    <StatusPage code="404" isBn={isBn} path={pathname}
      title={isBn ? 'পাতাটি পাওয়া যায়নি' : 'Page not found'}
      description={isBn ? 'এই ঠিকানায় কোনো পাতা নেই, অথবা পাতাটি সরানো হয়েছে।' : 'There is no page at this address, or it has moved.'} />
  );
}
