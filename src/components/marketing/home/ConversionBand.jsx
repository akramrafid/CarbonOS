'use client';

import React from 'react';
import Link from 'next/link';
import { useMarketingCopy } from '../useMarketingCopy';
import { CtaLink, PinnedDark } from '../MarketingPrimitives';

/** Section 08: conversion. Every action is a real route; "Request a Pilot" goes to the honest /pilot page. */
export default function ConversionBand() {
  const { conversion } = useMarketingCopy();

  return (
    <PinnedDark id="pilot-cta" aria-labelledby="conversion-title" className="relative overflow-hidden py-14 sm:py-16">
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-10 px-5 sm:px-8 lg:grid-cols-12 lg:items-end">
        <div className="lg:col-span-8">
          <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-fg-accent">{conversion.eyebrow}</p>
          <h2 id="conversion-title" className="mt-4 font-display text-[clamp(2rem,4.4vw,3.75rem)] font-extrabold leading-[1.02] tracking-tight text-fg-primary text-balance">
            {conversion.title}
          </h2>
          <p className="mt-5 max-w-2xl text-base leading-relaxed text-fg-secondary sm:text-lg">{conversion.lead}</p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap">
            <CtaLink href="/pilot" data-cta="conversion-primary">
              {conversion.primaryCta}
            </CtaLink>
            <CtaLink href="/platform/esg" variant="secondary" data-cta="conversion-secondary">
              {conversion.secondaryCta}
            </CtaLink>
          </div>
        </div>
        <ul className="grid gap-1 lg:col-span-4">
          {conversion.links.map((link) => (
            <li key={link.href}>
              <Link
                href={link.href}
                className="flex min-h-[44px] items-center border-b border-border-subtle text-sm font-semibold text-fg-secondary transition-colors hover:text-fg-primary focus-ring-standard"
              >
                {link.label}
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </PinnedDark>
  );
}
