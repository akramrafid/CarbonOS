'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { CtaLink, StatusChip } from '../MarketingPrimitives';
import { SolarShirt, SolarFactory, SolarTree, SolarLeaf } from '../../ui/PremiumIcon';

const SOLUTION_ICONS = {
  rmg: SolarShirt,
  manufacturing: SolarFactory,
  developers: SolarTree,
  agriculture: SolarLeaf,
};

/** /solutions: concrete workflows per audience, with what is available, needs configuration, or is planned. */
export default function SolutionsView() {
  const { solutions, common } = useMarketingCopy();

  return (
    <div className="w-full">
      <header className="border-b border-border-subtle">
        <div className="mx-auto flex max-w-7xl flex-col gap-5 px-5 py-12 sm:px-8 sm:py-16">
          <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-fg-accent">{solutions.eyebrow}</p>
          <h1 className="max-w-4xl font-display text-[clamp(2.25rem,5vw,4rem)] font-extrabold leading-[1.04] tracking-tight text-fg-primary text-balance">
            {solutions.title}
          </h1>
          <p className="max-w-3xl text-base leading-relaxed text-fg-secondary sm:text-lg">{solutions.lead}</p>
          <nav aria-label={solutions.eyebrow} className="pt-2">
            <ul className="flex flex-wrap gap-2">
              {solutions.sections.map((s) => (
                <li key={s.id}>
                  <a
                    href={`#${s.id}`}
                    className="inline-flex min-h-[44px] items-center rounded-full border border-border-strong px-4 text-sm font-semibold text-fg-primary hover:bg-fg-primary/5 focus-ring-standard"
                  >
                    {s.name}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </header>

      {solutions.sections.map((section, index) => {
        const SectionIcon = SOLUTION_ICONS[section.id] || SolarLeaf;
        return (
        <section
          key={section.id}
          id={section.id}
          aria-labelledby={`solution-${section.id}`}
          className={`scroll-mt-20 border-b border-border-subtle py-12 sm:py-16 ${index % 2 ? 'bg-bg-muted' : 'bg-bg-canvas'}`}
        >
          <div className="mx-auto grid max-w-7xl grid-cols-1 gap-10 px-5 sm:px-8 lg:grid-cols-12">
            <div className="flex flex-col gap-4 lg:col-span-5">
              <div className="flex items-center gap-3">
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-border-subtle bg-bg-surface text-secondary-accent">
                  <SectionIcon size={24} aria-hidden="true" />
                </span>
                <p className="font-mono text-xs font-semibold text-fg-muted tabular-nums">{String(index + 1).padStart(2, '0')}</p>
              </div>
              <h2 id={`solution-${section.id}`} className="font-display text-[length:var(--type-h2)] font-bold leading-tight text-fg-primary">
                {section.name}
              </h2>
              <p className="text-base leading-relaxed text-fg-secondary">{section.intro}</p>
              <div className="pt-2">
                <CtaLink href={section.route} variant="secondary" data-cta={`solution-${section.id}`}>
                  {section.cta}
                </CtaLink>
              </div>
            </div>
            <div className="grid grid-cols-1 gap-10 lg:col-span-7 xl:grid-cols-2">
              <div>
                <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">{solutions.workflowLabel}</h3>
                <ol className="mt-4 grid gap-4">
                  {section.steps.map((step, i) => (
                    <li key={step} className="grid grid-cols-[1.75rem_1fr] gap-3 text-sm leading-relaxed text-fg-primary">
                      <span className="flex h-6 w-6 items-center justify-center rounded-full border border-border-strong font-mono text-[11px] font-semibold text-fg-secondary">
                        {i + 1}
                      </span>
                      {step}
                    </li>
                  ))}
                </ol>
              </div>
              <div>
                <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">{solutions.supportLabel}</h3>
                <ul className="mt-4 divide-y divide-border-subtle border-y border-border-subtle">
                  {section.support.map((item) => (
                    <li key={item.text} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
                      <span className="text-sm text-fg-primary">{item.text}</span>
                      <StatusChip status={item.status} labels={common} />
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </section>
        );
      })}
    </div>
  );
}
