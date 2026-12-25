'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { SolarArrowRight } from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro, PinnedDark } from '../MarketingPrimitives';
import { ATLAS_PLACES, ATLAS_SIZE } from '../geo/atlasPoints';

const [WIDTH, HEIGHT] = ATLAS_SIZE;

/** Four kinds of work and where they happen. `map` is a drawing rendered on the server: no request, no live data. */
export default function Applications({ map }) {
  const { applications: text } = useMarketingCopy();
  const [current, setCurrent] = useState(null);

  return (
    <PinnedDark id="applications" aria-labelledby="applications-title" className="scroll-mt-20 py-14 sm:py-16">
      <div className="mx-auto grid max-w-7xl gap-x-12 gap-y-10 px-5 sm:px-8 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <SectionIntro id="applications-title" title={text.title} lead={text.lead} />
          <ul className="mt-8">
            {text.items.map((item) => (
              <li key={item.id} className="border-t border-border-subtle">
                <Link href={`/solutions#${item.id}`} data-application={item.id}
                  onMouseEnter={() => setCurrent(item.id)} onMouseLeave={() => setCurrent(null)} onFocus={() => setCurrent(item.id)} onBlur={() => setCurrent(null)}
                  className="group grid gap-x-8 gap-y-1 py-5 focus-ring-standard sm:grid-cols-[15rem_1fr_auto] sm:items-center">
                  <span>
                    <span className="block font-display text-lg font-bold leading-snug text-fg-primary group-hover:text-fg-accent">{item.name}</span>
                    <span className="block text-ui text-fg-secondary">{item.where}</span>
                  </span>
                  <span className="text-base leading-relaxed text-fg-secondary">{item.line}</span>
                  <span className="inline-flex items-center gap-1.5 text-ui font-semibold text-fg-accent">
                    <span className="sm:sr-only">{text.more}</span><SolarArrowRight size={18} aria-hidden="true" />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
        <figure className="mx-auto w-full max-w-[27rem] lg:col-span-5 lg:mr-0">
          <div data-atlas-map role="img" aria-label={text.mapLabel} className="relative w-full overflow-hidden rounded-surface border border-border-subtle" style={{ aspectRatio: `${WIDTH} / ${HEIGHT}` }}>
            {map}
            {text.items.map((item) => {
              const [x, y] = ATLAS_PLACES[item.place];
              const active = item.id === current;
              return (
                <span key={item.id} data-active={active} className="absolute flex items-center gap-2" style={{ left: `${(x / WIDTH) * 100}%`, top: `${(y / HEIGHT) * 100}%`, transform: `translate(${x / WIDTH > 0.6 ? 'calc(-100% + 0.5rem)' : '-0.5rem'}, -50%)` }}>
                  <span className={`h-4 w-4 shrink-0 rounded-full border-2 border-accent transition-colors duration-micro ${active ? 'bg-accent' : 'bg-bg-canvas'}`} />
                  <span className={`max-w-[8rem] text-caption font-semibold leading-tight ${active ? 'text-fg-accent' : 'text-fg-primary'} ${x / WIDTH > 0.6 ? 'order-first text-right' : ''}`}>{item.name}</span>
                </span>
              );
            })}
          </div>
          <figcaption className="mt-3 text-caption text-fg-muted">{text.mapNote}</figcaption>
        </figure>
      </div>
    </PinnedDark>
  );
}
