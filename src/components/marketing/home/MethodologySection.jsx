'use client';

import React from 'react';
import Link from 'next/link';
import { IconWell, SolarArrowRight, SolarCpu, SolarCalculator } from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro } from '../MarketingPrimitives';

// Swatches reuse the scientific provenance tokens from src/styles/tokens.css.
const CLASS_SWATCH = {
  measured: 'bg-[color:var(--color-prov-live)]',
  calculated: 'bg-[color:var(--color-prov-calculated)]',
  modelled: 'bg-[color:var(--color-prov-estimated)]',
  external: 'bg-[color:var(--color-status-info)]',
  demo: 'bg-[color:var(--color-prov-demo)]',
  synthetic: 'bg-[color:var(--color-prov-synthetic)] opacity-60',
  verified: 'border-2 border-dashed border-fg-muted bg-transparent',
};

/** Section 07: data classes, the scientific pipeline, the role of AI and the verification boundary. */
export default function MethodologySection() {
  const { methodology } = useMarketingCopy();
  const steps = methodology.pipeline;

  return (
    <section id="methodology" aria-labelledby="methodology-title" className="scroll-mt-20 border-t border-border-subtle bg-bg-muted py-14 sm:py-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <SectionIntro id="methodology-title" eyebrow={methodology.eyebrow} title={methodology.title} lead={methodology.lead} />

        <div className="mt-14">
          <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">{methodology.pipelineLabel}</h3>
          <ol className="relative mt-6 grid grid-cols-1 gap-6 sm:grid-cols-5 sm:gap-4">
            <svg aria-hidden="true" focusable="false" className="pointer-events-none absolute left-0 top-[11px] hidden h-1 w-full sm:block" preserveAspectRatio="none" viewBox="0 0 100 2">
              <line x1="2" x2="98" y1="1" y2="1" className="cos-pipeline-line" pathLength="1" vectorEffect="non-scaling-stroke" />
            </svg>
            {steps.map((step, i) => (
              <li key={step.id} className="relative flex gap-4 sm:flex-col sm:gap-3">
                <span
                  className={`relative z-10 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 font-mono text-[10px] font-bold ${
                    i === steps.length - 1 ? 'border-accent bg-accent text-fg-inverse' : 'border-border-strong bg-bg-muted text-fg-primary'
                  }`}
                >
                  {i + 1}
                </span>
                <span className="flex flex-col gap-1">
                  <span className="text-sm font-bold text-fg-primary">{step.name}</span>
                  <span className="text-xs leading-relaxed text-fg-secondary">{step.body}</span>
                </span>
              </li>
            ))}
          </ol>
        </div>

        <div className="mt-16 grid grid-cols-1 gap-12 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">{methodology.classesLabel}</h3>
            <dl className="mt-4 divide-y divide-border-subtle border-y border-border-subtle">
              {methodology.classes.map((item) => (
                <div key={item.id} data-data-class={item.id} className="grid grid-cols-[1rem_1fr] gap-x-4 gap-y-1 py-3.5 sm:grid-cols-[1rem_14rem_1fr]">
                  <span aria-hidden="true" className={`mt-1.5 h-3 w-3 rounded-sm ${CLASS_SWATCH[item.id]}`} />
                  <dt className="text-sm font-semibold text-fg-primary">{item.name}</dt>
                  <dd className="col-start-2 text-sm leading-relaxed text-fg-secondary sm:col-start-3">{item.body}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="flex flex-col gap-6 lg:col-span-5">
            <div className="group rounded-2xl border border-border-subtle bg-bg-surface p-6 shadow-xs transition-[border-color,box-shadow] duration-200 hover:border-border-strong">
              <div className="flex items-center gap-3.5">
                <IconWell size="sm" tone="emerald">
                  <SolarCpu size={19} aria-hidden="true" />
                </IconWell>
                <h3 className="font-display text-lg font-bold text-fg-primary">
                  {methodology.aiTitle}
                </h3>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-fg-secondary">{methodology.aiBody}</p>
            </div>
            <div className="group rounded-2xl border border-border-subtle bg-bg-surface p-6 shadow-xs transition-[border-color,box-shadow] duration-200 hover:border-border-strong">
              <div className="flex items-center gap-3.5">
                <IconWell size="sm" tone="emerald">
                  <SolarCalculator size={19} aria-hidden="true" />
                </IconWell>
                <h3 className="font-display text-lg font-bold text-fg-primary">
                  {methodology.uncertaintyTitle}
                </h3>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-fg-secondary">{methodology.uncertaintyBody}</p>
            </div>
            <ul className="grid gap-1">
              {methodology.links.map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="group flex min-h-[44px] items-center justify-between gap-3 border-b border-border-subtle text-sm font-semibold text-fg-primary hover:text-fg-accent focus-ring-standard"
                  >
                    {link.label}
                    <SolarArrowRight size={16} aria-hidden="true" className="transition-transform duration-200 group-hover:translate-x-0.5" />
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
