'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { CtaLink } from '../MarketingPrimitives';
import { CapabilityStatus } from '../../ui/CapabilityStatus';

/** /solutions: concrete workflows per audience, each line with its status from inference/capabilities.json. */
export default function SolutionsView() {
  const { solutions } = useMarketingCopy();
  return (
    <div className="mx-auto w-full max-w-7xl px-5 pb-16 pt-12 sm:px-8 sm:pt-16">
      <header className="grid gap-x-10 gap-y-6 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <h1 className="font-display text-[length:var(--type-h1)] font-extrabold leading-tight tracking-tight text-fg-primary text-balance">{solutions.title}</h1>
          <p className="mt-4 max-w-prose text-base leading-relaxed text-fg-secondary">{solutions.lead}</p>
        </div>
        <nav aria-label={solutions.contents} className="lg:col-span-4">
          <ul className="border-l border-border-strong pl-4 text-ui font-semibold">
            {solutions.sections.map((s) => (
              <li key={s.id}><a href={`#${s.id}`} className="inline-flex min-h-[44px] items-center text-accent underline-offset-4 hover:underline focus-ring-standard lg:min-h-[32px]">{s.name}</a></li>
            ))}
          </ul>
        </nav>
      </header>

      {solutions.sections.map((section) => (
        <section key={section.id} id={section.id} aria-labelledby={`solution-${section.id}`}
          className="mt-12 grid scroll-mt-20 grid-cols-1 gap-x-10 gap-y-8 border-t border-border-subtle pt-10 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <h2 id={`solution-${section.id}`} className="font-display text-2xl font-bold leading-tight text-fg-primary text-balance">{section.name}</h2>
            <p className="mt-3 text-base leading-relaxed text-fg-secondary">{section.intro}</p>
            <CtaLink href={section.route} variant="secondary" data-cta={`solution-${section.id}`} className="mt-5">{section.cta}</CtaLink>
          </div>
          <div className="lg:col-span-4">
            <h3 className="text-ui font-semibold text-fg-primary">{solutions.workflowLabel}</h3>
            <ol className="mt-3 list-decimal space-y-3 pl-5 text-ui leading-relaxed text-fg-secondary marker:text-fg-muted">
              {section.steps.map((step) => <li key={step}>{step}</li>)}
            </ol>
          </div>
          <div className="lg:col-span-4">
            <h3 className="text-ui font-semibold text-fg-primary">{solutions.supportLabel}</h3>
            <ul className="mt-3 divide-y divide-border-subtle border-y border-border-subtle">
              {section.support.map((item) => (
                <li key={item.text} className="py-3 text-ui text-fg-primary">{item.text}<span className="mt-1.5 block"><CapabilityStatus id={item.capability} /></span></li>
              ))}
            </ul>
          </div>
        </section>
      ))}
    </div>
  );
}
