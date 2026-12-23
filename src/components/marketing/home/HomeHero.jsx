'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { CtaLink, PinnedDark } from '../MarketingPrimitives';

/**
 * The opening. The heading and the lead are plain text in the server's HTML and are never animated, so they are readable
 * before the globe has loaded. `globe` is rendered on the server.
 */
export default function HomeHero({ globe }) {
  const { hero } = useMarketingCopy();

  return (
    <PinnedDark aria-labelledby="home-hero-title" className="relative isolate overflow-hidden">
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-y-10 px-5 py-10 sm:px-8 lg:min-h-[min(46rem,calc(100svh-5rem))] lg:grid-cols-12 lg:gap-x-10 lg:py-16">
        <div className="relative z-10 flex flex-col justify-center gap-6 lg:col-span-7">
          <h1 id="home-hero-title" className="font-display text-[clamp(3.25rem,7.4vw,6.25rem)] font-extrabold leading-[0.95] tracking-[-0.035em] text-fg-primary">
            {hero.titleLines.map((line, index) => (
              <span key={line} className={`block ${index === hero.titleLines.length - 1 ? 'text-fg-accent' : ''}`}>{line}</span>
            ))}
          </h1>
          <p className="font-display text-xl font-semibold tracking-tight text-fg-primary sm:text-2xl">{hero.positioning}</p>
          <p className="max-w-[40rem] text-base leading-relaxed text-fg-secondary sm:text-lg">{hero.lead}</p>
          <div className="flex flex-col gap-3 pt-1 sm:flex-row sm:flex-wrap">
            <CtaLink href="#demo" data-cta="hero-primary">{hero.primaryCta}</CtaLink>
            <CtaLink href="/pilot" variant="secondary" data-cta="hero-secondary">{hero.secondaryCta}</CtaLink>
          </div>
          <p className="max-w-[40rem] text-ui text-fg-secondary">{hero.status}</p>
        </div>

        <figure className="relative flex flex-col items-center lg:col-span-5">
          <div className="relative w-full max-w-[22rem] sm:max-w-[28rem] lg:absolute lg:left-0 lg:top-1/2 lg:w-[min(46rem,52vw)] lg:max-w-none lg:-translate-y-1/2">
            {globe}
          </div>
          <figcaption className="mt-4 text-caption text-fg-muted lg:absolute lg:bottom-0 lg:right-0 lg:mt-0">
            <span className="sr-only">{hero.visualLabel}. </span>{hero.visualCaption}
          </figcaption>
        </figure>
      </div>
    </PinnedDark>
  );
}
