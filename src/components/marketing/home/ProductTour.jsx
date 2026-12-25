'use client';

import React from 'react';
import { useTranslation } from 'react-i18next';
import { useMarketingCopy } from '../useMarketingCopy';
import { useRovingTabs } from '../useRovingTabs';
import { SectionIntro, CtaLink } from '../MarketingPrimitives';
import { StatusChip } from '../../ui/StatusChip';
import { TOUR_SHOTS, TOUR_IMAGE_BASE, TOUR_SIZE } from '../../../content/marketing/tourShots';

const PHONE = '(max-width: 639px)';
const srcSet = (name, view, theme, format) => TOUR_SIZE[view].widths.map((w) => `${TOUR_IMAGE_BASE}/${name}-${view}-${theme}-${w}.${format} ${w}w`).join(', ');

/** A picture of the page as it looks on a phone below 640 px, and as it looks on a desktop above. */
function Screenshot({ name, theme, alt, className }) {
  const { desktop, phone } = TOUR_SIZE;
  return (
    <picture className={className}>
      {['avif', 'webp'].map((f) => <source key={`p${f}`} media={PHONE} type={`image/${f}`} srcSet={srcSet(name, 'phone', theme, f)} width={phone.width} height={phone.height} sizes="100vw" />)}
      <source type="image/avif" srcSet={srcSet(name, 'desktop', theme, 'avif')} sizes="(min-width: 1280px) 1216px, 100vw" />
      <img src={`${TOUR_IMAGE_BASE}/${name}-desktop-${theme}-1440.webp`} srcSet={srcSet(name, 'desktop', theme, 'webp')} sizes="(min-width: 1280px) 1216px, 100vw"
        alt={alt} width={desktop.width} height={desktop.height} loading="lazy" decoding="async" className="block h-auto w-full" />
    </picture>
  );
}

/** The product: real pictures of this release, one per area. */
export default function ProductTour() {
  const { i18n } = useTranslation();
  const { tour, common } = useMarketingCopy();
  const { index, select, onKeyDown, tabRef } = useRovingTabs(tour.tabs.length);
  const tab = tour.tabs[index];
  const shot = TOUR_SHOTS[tab.id];
  const name = `${tab.id}-${i18n.language === 'bn' ? 'bn' : 'en'}`;
  const alt = `${tour.captionPrefix} ${tab.label}. ${tab.body}`;

  return (
    <section id="product" aria-labelledby="tour-title" className="scroll-mt-20 bg-bg-muted py-14 sm:py-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <SectionIntro id="tour-title" title={tour.title} lead={tour.lead} />
        <div role="tablist" aria-label={tour.tabsLabel} onKeyDown={onKeyDown} className="-mx-5 mt-8 flex gap-6 overflow-x-auto border-b border-border-subtle px-5 sm:mx-0 sm:px-0">
          {tour.tabs.map((item, i) => (
            <button key={item.id} ref={tabRef(i)} type="button" role="tab" id={`tour-tab-${item.id}`} aria-selected={i === index} aria-controls="tour-panel" tabIndex={i === index ? 0 : -1} onClick={() => select(i)}
              className={`min-h-[48px] shrink-0 border-b-2 text-ui font-semibold focus-ring-standard ${i === index ? 'border-accent text-fg-primary' : 'border-transparent text-fg-secondary hover:text-fg-primary'}`}>
              {item.label}
            </button>
          ))}
        </div>
        <div role="tabpanel" id="tour-panel" aria-labelledby={`tour-tab-${tab.id}`} className="mt-6">
          <figure key={tab.id}>
            <figcaption className="mb-5 flex flex-wrap items-center justify-between gap-x-8 gap-y-2">
              <p className="max-w-2xl text-base leading-relaxed text-fg-primary">{tab.body}</p>
              <span className="flex flex-wrap items-center gap-x-6">
                <StatusChip tone="waiting">{common.demoBadge}</StatusChip>
                <CtaLink href={shot.route} variant="quiet" data-cta={`tour-${tab.id}`}>{common.openWorkspace}</CtaLink>
              </span>
            </figcaption>
            <div className="mx-auto max-w-[24rem] overflow-hidden rounded-surface border border-border-strong sm:max-w-none">
              <Screenshot name={name} theme="light" alt={alt} className="block dark:hidden" />
              <Screenshot name={name} theme="dark" alt={alt} className="hidden dark:block" />
            </div>
          </figure>
        </div>
      </div>
    </section>
  );
}
