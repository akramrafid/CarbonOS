'use client';

import React from 'react';
import {
  SolarCheckCircle,
  SolarEarth,
  SolarWater,
  SolarFactory,
  SolarBillList,
  SolarTable,
} from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { CtaLink, PinnedDark } from '../MarketingPrimitives';

const RAIL_ICONS = {
  planet: SolarEarth,
  delta: SolarWater,
  facility: SolarFactory,
  document: SolarBillList,
  ledger: SolarTable,
};

/**
 * Flagship opening. The H1 and lead are static text in the server-rendered HTML (the LCP element is never animated
 * or hidden); only the CTA row, proof points and scale rail use the finite `cos-rise` entrance.
 * `globe` is the server-rendered <PlanetGlobe />, so its path data never enters the client bundle.
 */
export default function HomeHero({ globe }) {
  const { hero, common } = useMarketingCopy();

  return (
    <PinnedDark aria-labelledby="home-hero-title" className="relative isolate overflow-hidden">
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-y-10 px-5 pb-12 pt-10 sm:px-8 lg:min-h-[min(46rem,calc(100svh-9rem))] lg:grid-cols-12 lg:gap-x-10 lg:pb-16 lg:pt-16">
        <div className="relative z-10 flex flex-col justify-center gap-6 lg:col-span-7">
          <p className="font-mono text-xs font-semibold uppercase tracking-[0.2em] text-fg-accent">{hero.eyebrow}</p>
          <h1
            id="home-hero-title"
            className="font-display text-[clamp(3.25rem,7.4vw,6.25rem)] font-extrabold leading-[0.95] tracking-[-0.035em] text-fg-primary"
          >
            {hero.titleLines.map((line, index) => (
              <span key={line} className={`block ${index === hero.titleLines.length - 1 ? 'text-fg-accent' : ''}`}>
                {line}
              </span>
            ))}
          </h1>
          <p className="font-display text-[clamp(1.2rem,2vw,1.6rem)] font-semibold tracking-tight text-fg-primary">
            {hero.positioning}
          </p>
          <p className="max-w-[40rem] text-base leading-relaxed text-fg-secondary sm:text-lg">{hero.lead}</p>
          <div className="cos-rise flex flex-col gap-3 pt-1 sm:flex-row sm:flex-wrap">
            <CtaLink href="#demo" data-cta="hero-primary">
              {hero.primaryCta}
            </CtaLink>
            <CtaLink href="/pilot" variant="secondary" data-cta="hero-secondary">
              {hero.secondaryCta}
            </CtaLink>
          </div>
          <ul className="cos-rise cos-rise-2 grid gap-2 pt-2 text-sm text-fg-secondary">
            {hero.proofPoints.map((point) => (
              <li key={point} className="flex items-start gap-2.5">
                <SolarCheckCircle size={18} aria-hidden="true" className="mt-0.5 shrink-0 text-fg-accent" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>

        <figure className="relative flex flex-col items-center gap-3 lg:col-span-5 lg:justify-center">
          <div className="relative w-full max-w-[22rem] sm:max-w-[28rem] lg:absolute lg:left-0 lg:top-1/2 lg:w-[min(46rem,52vw)] lg:max-w-none lg:-translate-y-1/2">
            {globe}
          </div>
          <figcaption className="relative z-10 flex max-w-xs items-start gap-2 text-xs leading-snug text-fg-muted lg:absolute lg:bottom-0 lg:right-0">
            <span className="shrink-0 rounded border border-border-strong px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-fg-secondary">
              {common.illustrationBadge}
            </span>
            <span>
              <span className="sr-only">{hero.visualLabel}. </span>
              {hero.visualCaption}
            </span>
          </figcaption>
        </figure>
      </div>

      <div className="relative z-10 border-t border-border-subtle bg-bg-canvas/60">
        <ol
          aria-label={hero.railLabel}
          className="cos-rise cos-rise-3 mx-auto grid max-w-7xl grid-cols-2 gap-px px-5 sm:grid-cols-5 sm:px-8"
        >
          {hero.rail.map((step, index) => {
            const Icon = RAIL_ICONS[step.id];
            return (
              <li
                key={step.id}
                className={`relative flex items-start gap-3 py-5 pr-3 ${index === hero.rail.length - 1 ? 'col-span-2 sm:col-span-1' : ''}`}
              >
                <span className="font-mono text-[11px] font-semibold text-fg-muted tabular-nums">{`0${index + 1}`}</span>
                <Icon size={20} aria-hidden="true" className={index === hero.rail.length - 1 ? 'text-fg-accent' : 'text-secondary-accent'} />
                <span className="flex min-w-0 flex-col">
                  <span className="text-sm font-semibold text-fg-primary">{step.label}</span>
                  <span className="font-mono text-[11px] text-fg-muted">{step.meta}</span>
                </span>
              </li>
            );
          })}
        </ol>
      </div>
    </PinnedDark>
  );
}
