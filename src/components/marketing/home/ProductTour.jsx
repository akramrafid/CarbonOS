'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { useRovingTabs } from '../useRovingTabs';
import { SectionIntro, CtaLink } from '../MarketingPrimitives';
import { TOUR_SHOTS, TOUR_IMAGE_SIZE, TOUR_IMAGE_BASE, tourImageSrcSet } from '../../../content/marketing/tourShots';

const SIZES = '(min-width: 1024px) 58vw, 100vw';

function Screenshot({ id, theme, alt, className }) {
  return (
    <picture className={className}>
      <source type="image/avif" srcSet={tourImageSrcSet(id, theme, 'avif')} sizes={SIZES} />
      <source type="image/webp" srcSet={tourImageSrcSet(id, theme, 'webp')} sizes={SIZES} />
      <img
        src={`${TOUR_IMAGE_BASE}/${id}-${theme}-1280.webp`}
        alt={alt}
        width={TOUR_IMAGE_SIZE.width}
        height={TOUR_IMAGE_SIZE.height}
        loading="lazy"
        decoding="async"
        className="block h-auto w-full"
      />
    </picture>
  );
}

/** Section 05: accessible tabbed tour of real screenshots, one per implemented product area. */
export default function ProductTour() {
  const { tour, common } = useMarketingCopy();
  // Vertical list on desktop, horizontal strip on phones: both arrow axes move between tabs.
  const { index, select, onKeyDown, tabRef } = useRovingTabs(tour.tabs.length, { orientation: 'both' });
  const tab = tour.tabs[index];
  const shot = TOUR_SHOTS[tab.id];
  const alt = `${tour.captionPrefix} ${shot.route} — ${tab.label}`;

  return (
    <section id="product" aria-labelledby="tour-title" className="scroll-mt-20 border-t border-border-subtle bg-bg-muted py-14 sm:py-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <SectionIntro id="tour-title" eyebrow={tour.eyebrow} title={tour.title} lead={tour.lead} />

        <div className="mt-12 grid grid-cols-1 gap-8 lg:grid-cols-12 lg:gap-10">
          <div
            role="tablist"
            aria-label={tour.tabsLabel}
            onKeyDown={onKeyDown}
            className="-mx-5 flex gap-1 overflow-x-auto px-5 pb-1 sm:-mx-8 sm:px-8 lg:col-span-4 lg:mx-0 lg:flex-col lg:overflow-visible lg:px-0"
          >
            {tour.tabs.map((item, i) => {
              const selected = i === index;
              return (
                <button
                  key={item.id}
                  ref={tabRef(i)}
                  type="button"
                  role="tab"
                  id={`tour-tab-${item.id}`}
                  aria-selected={selected}
                  aria-controls="tour-panel"
                  tabIndex={selected ? 0 : -1}
                  onClick={() => select(i)}
                  className={`flex min-h-[48px] shrink-0 items-center gap-3 rounded-md px-3 text-left text-sm font-semibold transition-colors focus-ring-standard lg:border-l-2 lg:rounded-none lg:px-4 ${
                    selected
                      ? 'bg-bg-surface text-fg-primary lg:border-accent lg:bg-transparent'
                      : 'text-fg-secondary hover:text-fg-primary lg:border-border-subtle'
                  }`}
                >
                  <span className="font-mono text-[11px] text-fg-muted tabular-nums">{String(i + 1).padStart(2, '0')}</span>
                  {item.label}
                </button>
              );
            })}
          </div>

          <div role="tabpanel" id="tour-panel" aria-labelledby={`tour-tab-${tab.id}`} className="lg:col-span-8">
            <figure key={tab.id} className="cos-enter">
              <div className="overflow-hidden rounded-lg border border-border-strong/50 bg-bg-surface shadow-[0_30px_80px_-40px_rgb(0_0_0/0.6)]">
                <div className="flex items-center gap-3 border-b border-border-subtle px-4 py-2.5">
                  <span aria-hidden="true" className="flex gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-border-strong/60" />
                    <span className="h-2.5 w-2.5 rounded-full bg-border-strong/60" />
                    <span className="h-2.5 w-2.5 rounded-full bg-border-strong/60" />
                  </span>
                  <span className="truncate font-mono text-xs text-fg-muted">{shot.route}</span>
                  <span className="ml-auto shrink-0 rounded border border-amber/60 bg-amber/10 px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-fg-primary">
                    {common.demoBadge}
                  </span>
                </div>
                <Screenshot id={tab.id} theme="light" alt={alt} className="block dark:hidden" />
                <Screenshot id={tab.id} theme="dark" alt={alt} className="hidden dark:block" />
              </div>
              <figcaption className="mt-5 grid gap-4 sm:grid-cols-[1fr_auto] sm:items-start">
                <div>
                  <p className="text-base leading-relaxed text-fg-primary">{tab.body}</p>
                  <p className="mt-2 text-xs text-fg-muted">
                    {tour.captionPrefix} <span className="font-mono">{shot.route}</span> {tour.captionSuffix}
                  </p>
                </div>
                <CtaLink href={shot.route} variant="quiet" data-cta={`tour-${tab.id}`}>
                  {common.openWorkspace}
                </CtaLink>
              </figcaption>
            </figure>
          </div>
        </div>
      </div>
    </section>
  );
}
