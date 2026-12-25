'use client';

import React from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Button } from '../ui/Button';
import { PageHeader } from '../ui/PageHeader';

const LINKS = {
  en: { back: 'Go back', home: 'Return to home', workspace: 'Open the carbon ledger' },
  bn: { back: 'ফিরে যান', home: 'প্রথম পাতায় যান', workspace: 'কার্বন লেজার খুলুন' },
};

/** Shared body of the 403 and 404 pages: what happened, the address asked for, and three ways out. */
export default function StatusPage({ code, title, description, path, isBn }) {
  const router = useRouter();
  const text = LINKS[isBn ? 'bn' : 'en'];
  const link = 'inline-flex min-h-[44px] items-center rounded-control px-5 text-ui font-semibold focus-ring-standard';
  return (
    <section data-status-page={code} className="mx-auto flex min-h-[70dvh] w-full max-w-2xl flex-col items-center justify-center px-4 py-16 text-center sm:px-6">
      <p className="text-ui font-semibold text-fg-secondary">{code}</p>
      <PageHeader title={title} description={description} align="center" className="mb-4 border-none pb-0" />
      <p className="mb-8 max-w-full break-all rounded-control border border-border-subtle bg-bg-surface px-4 py-2 font-mono text-ui text-fg-secondary">{path}</p>
      <div className="flex flex-wrap items-center justify-center gap-3">
        <Button variant="secondary" size="md" onClick={() => router.back()}>{text.back}</Button>
        <Link href="/" className={`${link} bg-accent text-fg-inverse`}>{text.home}</Link>
        <Link href="/platform/esg" className={`${link} border border-border-strong text-fg-primary`}>{text.workspace}</Link>
      </div>
    </section>
  );
}
