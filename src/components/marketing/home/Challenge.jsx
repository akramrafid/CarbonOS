'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro } from '../MarketingPrimitives';

/** The problem and the answer, side by side. No statistics: figures with sources are on /bangladesh-pilot. */
export default function Challenge() {
  const { gap } = useMarketingCopy();
  return (
    <section id="problem" aria-labelledby="gap-title" className="scroll-mt-20 bg-bg-canvas py-14 sm:py-16">
      <div className="mx-auto grid max-w-7xl gap-10 px-5 sm:px-8 lg:grid-cols-12">
        <SectionIntro id="gap-title" title={gap.title} lead={gap.lead} className="lg:col-span-5" />
        <ul className="lg:col-span-7">
          {gap.items.map((item) => (
            <li key={item.id} className="grid gap-x-8 gap-y-3 border-t border-border-subtle py-6 first:border-t-0 first:pt-0 sm:grid-cols-2">
              <div>
                <h3 className="font-display text-lg font-bold leading-snug text-fg-primary">{item.title}</h3>
                <p className="mt-2 text-base leading-relaxed text-fg-secondary"><span className="sr-only">{gap.breakLabel}: </span>{item.problem}</p>
              </div>
              <p className="border-l-2 border-accent pl-5 text-base leading-relaxed text-fg-primary">
                <span className="block text-ui font-semibold text-fg-accent">{gap.answerLabel}</span>{item.answer}
              </p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
