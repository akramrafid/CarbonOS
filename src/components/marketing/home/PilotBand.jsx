'use client';

import React from 'react';
import { SolarCheckCircle } from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { CtaLink, PinnedDark, SectionIntro } from '../MarketingPrimitives';

/** The closing band: what a pilot covers, what it is not, and where to ask for one. */
export default function PilotBand() {
  const { conversion, pilot } = useMarketingCopy();
  return (
    <PinnedDark id="pilot-cta" aria-labelledby="conversion-title" className="py-14 sm:py-16">
      <div className="mx-auto grid max-w-7xl gap-x-12 gap-y-10 px-5 sm:px-8 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <SectionIntro id="conversion-title" title={conversion.title} lead={conversion.lead} />
          <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap">
            <CtaLink href="/pilot" data-cta="conversion-primary">{conversion.primaryCta}</CtaLink>
            <CtaLink href="/bangladesh-pilot" variant="secondary" data-cta="conversion-secondary">{conversion.secondaryCta}</CtaLink>
          </div>
        </div>
        <div className="lg:col-span-5">
          <h3 className="font-display text-lg font-bold text-fg-primary">{pilot.scopeTitle}</h3>
          <ul className="mt-4 space-y-3">
            {pilot.scope.map((item) => (
              <li key={item} className="flex items-start gap-3 text-base leading-relaxed text-fg-secondary">
                <SolarCheckCircle size={20} aria-hidden="true" className="mt-1 shrink-0 text-fg-accent" />{item}
              </li>
            ))}
          </ul>
          <p className="mt-5 border-t border-border-subtle pt-4 text-ui leading-relaxed text-fg-secondary">{pilot.not.join(' ')}</p>
        </div>
      </div>
    </PinnedDark>
  );
}
