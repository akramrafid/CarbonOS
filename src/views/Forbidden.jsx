'use client';

import React from 'react';
import { usePathname, useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import StatusPage from '../components/layout/StatusPage';

const REASONS = {
  en: {
    signIn: 'Sign in to open this workspace.',
    expired: 'Your sign-in has expired. Sign in again to continue.',
    role: 'Your account does not have the role this page needs. An organisation administrator can grant it.',
    needs: 'Role needed',
  },
  bn: {
    signIn: 'এই ওয়ার্কস্পেস খুলতে সাইন ইন করুন।',
    expired: 'আপনার সাইন-ইনের মেয়াদ শেষ। আবার সাইন ইন করুন।',
    role: 'এই পাতার জন্য যে ভূমিকা দরকার তা আপনার অ্যাকাউন্টে নেই। প্রতিষ্ঠানের প্রশাসক এটি দিতে পারেন।',
    needs: 'প্রয়োজনীয় ভূমিকা',
  },
};

function reasonKey(reason) {
  if (reason === 'unauthenticated' || reason === 'auth_required') return 'signIn';
  return reason === 'token_expired' ? 'expired' : 'role';
}

export default function Forbidden() {
  const pathname = usePathname() || '/forbidden';
  const params = useSearchParams();
  const { i18n } = useTranslation();
  const isBn = Boolean(i18n.language?.startsWith('bn'));
  const text = REASONS[isBn ? 'bn' : 'en'];
  const role = params.get('required') || params.get('role');
  return (
    <StatusPage code="403" isBn={isBn} path={pathname}
      title={isBn ? 'প্রবেশের অনুমতি নেই' : 'Access restricted'}
      description={`${text[reasonKey(params.get('reason'))]}${role ? ` ${text.needs}: ${role}.` : ''}`} />
  );
}
