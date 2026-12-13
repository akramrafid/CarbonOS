'use client';

import React from 'react';
import Link from 'next/link';
import {
  StudioIcon,
  SolarArrowRight,
} from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro } from '../MarketingPrimitives';

const STUDIO_ICONS = {
  rmg: 'sector-fashion',
  manufacturing: 'industrial-facility',
  developers: 'solutions-forest',
  agriculture: 'farmers-leaf',
};

/** Section 06: four audiences, each linking to its workflow on /solutions. */
export default function IndustryStrip() {
  const { industries } = useMarketingCopy();

  return (
    <section id="industries" aria-labelledby="industries-title" className="scroll-mt-20 bg-bg-canvas py-14 sm:py-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <SectionIntro id="industries-title" eyebrow={industries.eyebrow} title={industries.title} lead={industries.lead} />
        <ul className="mt-14 grid grid-cols-1 border-t border-border-strong sm:grid-cols-2 lg:grid-cols-4">
          {industries.cards.map((card) => {
            const studioName = STUDIO_ICONS[card.id] || 'farmers-leaf';
            return (
              <li key={card.id} className="cos-reveal border-b border-border-subtle sm:border-r sm:[&:nth-child(2n)]:border-r-0 lg:[&:nth-child(2n)]:border-r lg:last:border-r-0">
                <Link
                  href={`/solutions#${card.id}`}
                  className="group flex h-full flex-col gap-4 p-6 transition-colors hover:bg-fg-primary/[0.03] focus-ring-standard lg:p-7"
                >
                  <StudioIcon as="span" name={studioName} size="md" />
                  <h3 className="font-display text-lg font-bold leading-snug text-fg-primary">{card.name}</h3>
                  <p className="flex-1 text-sm leading-relaxed text-fg-secondary">{card.line}</p>
                  <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-fg-accent">
                    {industries.more}
                    <SolarArrowRight size={16} aria-hidden="true" className="transition-transform duration-200 group-hover:translate-x-0.5" />
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      </div>
    </section>
  );
}
