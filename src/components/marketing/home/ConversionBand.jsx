'use client';

import React from 'react';
import Link from 'next/link';
import {
  StudioIcon,
  SolarArrowRight,
  SolarCheckCircle,
  SolarBook,
  SolarMonitor,
  SolarMail,
  SolarLogin,
  SolarShieldCheck,
} from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { CtaLink, PinnedDark } from '../MarketingPrimitives';

const LINK_ICONS = {
  '/company/framework-docs': SolarBook,
  '/#demo': SolarMonitor,
  '/pilot#contact': SolarMail,
  '/platform/esg': SolarLogin,
};

/** Section 08: conversion monolith. Every action is a real route; "Request a Pilot" goes to /pilot. */
export default function ConversionBand() {
  const { conversion, pilot } = useMarketingCopy();

  return (
    <PinnedDark
      id="pilot-cta"
      aria-labelledby="conversion-title"
      className="relative overflow-hidden border-t border-border-subtle py-14 sm:py-16"
    >
      {/* Subtle architectural drafting grid over the pinned Obsidian Forest band */}
      <div aria-hidden="true" className="cos-methodology-grid pointer-events-none absolute inset-0 opacity-75" />

      <div className="relative mx-auto max-w-7xl px-5 sm:px-8">
        <div className="cos-conversion-stage cos-card-sheen relative overflow-hidden rounded-3xl border border-border-strong/45 bg-bg-surface/90 shadow-elevated">
          {/* Precision 1px top specular light beam */}
          <div aria-hidden="true" className="cos-monolith-beam pointer-events-none absolute inset-x-0 top-0 h-px" />

          <div className="grid grid-cols-1 divide-y divide-border-subtle lg:grid-cols-12 lg:divide-x lg:divide-y-0">
            {/* Left 7 Cols: Flagship Statement, Studio Medallion & Primary CTAs */}
            <div className="flex flex-col justify-between gap-8 p-7 sm:p-10 lg:col-span-7 lg:p-12">
              <div>
                <div className="flex flex-wrap items-center gap-3.5">
                  <StudioIcon name="carbon-ledger" size="sm" />
                  <div className="flex items-center gap-2.5">
                    <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-accent" />
                    <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-fg-accent">
                      {conversion.eyebrow}
                    </p>
                  </div>
                </div>

                <h2
                  id="conversion-title"
                  className="mt-6 font-display text-[clamp(2rem,4.1vw,3.5rem)] font-extrabold leading-[1.03] tracking-[-0.03em] text-fg-primary text-balance"
                >
                  {conversion.title}
                </h2>

                <p className="mt-5 max-w-xl text-base leading-relaxed text-fg-secondary sm:text-lg text-pretty">
                  {conversion.lead}
                </p>

                <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap">
                  <CtaLink href="/pilot" data-cta="conversion-primary">
                    {conversion.primaryCta}
                  </CtaLink>
                  <CtaLink href="/platform/esg" variant="secondary" data-cta="conversion-secondary">
                    {conversion.secondaryCta}
                  </CtaLink>
                </div>
              </div>

              {/* Quiet boundary note grounded in pilot.not */}
              {pilot?.not?.[0] && (
                <div className="flex items-start gap-2.5 border-t border-border-subtle pt-5 text-xs leading-relaxed text-fg-muted">
                  <SolarShieldCheck size={16} aria-hidden="true" className="mt-0.5 shrink-0 text-fg-accent" />
                  <span>{`${pilot.not[0]} ${pilot.not[1] || ''}`.trim()}</span>
                </div>
              )}
            </div>

            {/* Right 5 Cols: Pilot Deliverables Spec + Tactile Quick-Access Directory */}
            <div className="flex flex-col justify-between bg-bg-canvas/55 lg:col-span-5">
              {/* Upper: Concrete Pilot Scope */}
              <div className="flex-1 border-b border-border-subtle p-6 sm:p-8">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-primary">
                    {pilot.scopeTitle}
                  </h3>
                  <span className="rounded-full border border-accent/35 bg-accent/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums text-fg-accent">
                    {String(pilot.scope.length).padStart(2, '0')}
                  </span>
                </div>

                <ul className="mt-5 space-y-3.5">
                  {pilot.scope.map((item) => (
                    <li key={item} className="flex items-start gap-3 text-sm leading-relaxed text-fg-secondary">
                      <SolarCheckCircle
                        size={18}
                        aria-hidden="true"
                        className="mt-0.5 shrink-0 text-fg-accent"
                      />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Lower: Direct Action Links */}
              <ul className="divide-y divide-border-subtle">
                {conversion.links.map((link) => {
                  const Icon = LINK_ICONS[link.href] || SolarBook;
                  return (
                    <li key={link.href}>
                      <Link
                        href={link.href}
                        className="focus-ring-standard group flex min-h-[52px] items-center justify-between gap-3 px-6 py-3.5 text-sm font-semibold text-fg-secondary transition-colors duration-200 hover:bg-bg-elevated/55 hover:text-fg-primary sm:px-8"
                      >
                        <span className="flex min-w-0 items-center gap-3">
                          <span
                            aria-hidden="true"
                            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border-subtle bg-bg-surface/90 text-fg-muted transition-colors duration-200 group-hover:border-accent/45 group-hover:text-fg-accent"
                          >
                            <Icon size={16} />
                          </span>
                          <span className="leading-snug">{link.label}</span>
                        </span>
                        <span
                          aria-hidden="true"
                          className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-border-subtle bg-bg-surface/75 text-fg-muted transition-[transform,border-color,color] duration-200 group-hover:translate-x-0.5 group-hover:border-accent/45 group-hover:text-fg-accent"
                        >
                          <SolarArrowRight size={14} />
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          </div>
        </div>
      </div>
    </PinnedDark>
  );
}
