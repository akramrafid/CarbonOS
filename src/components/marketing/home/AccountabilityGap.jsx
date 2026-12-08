'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro } from '../MarketingPrimitives';

/** Section 01: the problem, told as six editorial rows (where it breaks / what CarbonOS does). No statistics. */
export default function AccountabilityGap() {
  const { gap } = useMarketingCopy();

  return (
    <section id="problem" aria-labelledby="gap-title" className="scroll-mt-20 bg-bg-canvas py-14 sm:py-16">
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-12 px-5 sm:px-8 lg:grid-cols-12 lg:gap-10">
        <div className="lg:col-span-5">
          <div className="lg:sticky lg:top-28">
            <SectionIntro id="gap-title" eyebrow={gap.eyebrow} title={gap.title} lead={gap.lead} />
            <aside className="mt-10 border-l-2 border-accent pl-5">
              <h3 className="font-display text-lg font-bold text-fg-primary">{gap.whyTitle}</h3>
              <p className="mt-2 text-sm leading-relaxed text-fg-secondary">{gap.whyBody}</p>
            </aside>
          </div>
        </div>

        <ol className="lg:col-span-7">
          <li aria-hidden="true" className="hidden grid-cols-[3rem_1fr_1fr] gap-6 border-b border-border-strong pb-3 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted sm:grid">
            <span />
            <span>{gap.breakLabel}</span>
            <span>{gap.answerLabel}</span>
          </li>
          {gap.items.map((item, index) => (
            <li
              key={item.id}
              className="cos-reveal grid grid-cols-[2.5rem_1fr] gap-x-4 gap-y-3 border-b border-border-subtle py-7 sm:grid-cols-[3rem_1fr_1fr] sm:gap-6"
            >
              <span className="font-mono text-sm font-semibold text-fg-accent tabular-nums">{String(index + 1).padStart(2, '0')}</span>
              <div>
                <h3 className="font-display text-lg font-bold leading-snug text-fg-primary">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-fg-secondary">
                  <span className="sr-only">{gap.breakLabel}: </span>
                  {item.problem}
                </p>
              </div>
              <p className="col-start-2 border-l border-border-strong/60 pl-4 text-sm leading-relaxed text-fg-primary sm:col-start-auto sm:mt-[2.15rem]">
                <span className="mb-1 block font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-fg-accent sm:hidden">
                  {gap.answerLabel}
                </span>
                <span className="sr-only hidden sm:inline">{gap.answerLabel}: </span>
                {item.answer}
              </p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
