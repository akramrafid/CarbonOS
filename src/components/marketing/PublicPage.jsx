'use client';

import React from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { PageHeader } from '../ui/PageHeader';
import { CapabilityStatus } from '../ui/CapabilityStatus';
import { PUBLIC_PAGES } from '../../content/marketing/publicPages';

export function PublicLinks({ links }) {
  return (
    <p className="mt-10 flex flex-wrap gap-x-6 text-ui font-semibold">
      {links.map(([label, href]) => <Link key={href} href={href} className="inline-flex min-h-[44px] items-center text-accent underline underline-offset-4 focus-ring-standard">{label}</Link>)}
    </p>
  );
}

export function PublicSection({ id, title, body, rows, list, children }) {
  return (
    <section aria-label={title} id={id} className="mt-12 scroll-mt-24">
      <h2 className="text-xl font-bold text-fg-primary">{title}</h2>
      {body && <p className="mt-3 max-w-prose text-base leading-relaxed text-fg-secondary">{body}</p>}
      {rows && (
        <dl className="mt-3 divide-y divide-border-subtle border-y border-border-subtle">
          {rows.map(([term, text]) => (
            <div key={term} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[14rem_1fr]">
              <dt className="font-semibold text-fg-primary">{term}</dt>
              <dd className="text-base leading-relaxed text-fg-secondary">{text}</dd>
            </div>
          ))}
        </dl>
      )}
      {list && (
        <ul className="mt-3 max-w-prose list-disc space-y-2 pl-5 text-base leading-relaxed text-fg-secondary">
          {list.map((line) => <li key={line}>{line}</li>)}
        </ul>
      )}
      {children}
    </section>
  );
}

export function PublicShell({ title, intro, children }) {
  return (
    <div className="mx-auto w-full max-w-4xl px-6 pb-16 pt-12 sm:pt-16 lg:px-12">
      <PageHeader title={title} description={intro} />
      {children}
    </div>
  );
}

/** A plain public page; `page` is a key of PUBLIC_PAGES. */
export default function PublicPage({ page }) {
  const { i18n } = useTranslation();
  const text = PUBLIC_PAGES[i18n.language?.startsWith('bn') ? 'bn' : 'en'][page];
  return (
    <PublicShell title={text.title} intro={text.intro}>
      {text.capability && <CapabilityStatus id={text.capability} withNote className="mt-4" />}
      {text.sections.map((s) => <PublicSection key={s.title} {...s} />)}
      <PublicLinks links={text.links} />
    </PublicShell>
  );
}
