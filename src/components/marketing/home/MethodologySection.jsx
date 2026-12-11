'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import {
  StudioIcon,
  IconWell,
  SolarArrowRight,
  SolarChevronRight,
  SolarBillList,
  SolarFileCheck,
  SolarShieldCheck,
  SolarCalculator,
  SolarFingerprint,
  SolarCheckCircle,
  SolarShieldWarning,
  SolarBook,
  SolarLayers,
  SolarCpu,
} from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro } from '../MarketingPrimitives';

// Provenance swatch + scope styling strictly bound to semantic tokens in src/styles/tokens.css.
const CLASS_TONE_VAR = {
  measured: 'var(--color-prov-live)',
  calculated: 'var(--color-prov-calculated)',
  modelled: 'var(--color-prov-estimated)',
  external: 'var(--color-status-info)',
  demo: 'var(--color-prov-demo)',
  synthetic: 'var(--color-prov-synthetic)',
  verified: 'var(--color-fg-muted)',
};

const PIPELINE_ICONS = {
  activity: SolarBillList,
  review: SolarFileCheck,
  factor: SolarShieldCheck,
  calc: SolarCalculator,
  result: SolarFingerprint,
};

const DOC_ICONS = {
  '/company/framework-docs': SolarBook,
  '/company/trust': SolarShieldCheck,
  '/how-it-works': SolarLayers,
  '/technology': SolarCpu,
};

/** Section 07: data classes, the scientific pipeline, the role of AI and the verification boundary. */
export default function MethodologySection() {
  const { methodology } = useMarketingCopy();
  const steps = methodology.pipeline;
  const [activeStep, setActiveStep] = useState(steps.length - 1);
  const [activeClass, setActiveClass] = useState(null);

  const progressPct = steps.length > 0 ? ((activeStep + 1) / steps.length) * 100 : 100;

  return (
    <section
      id="methodology"
      aria-labelledby="methodology-title"
      className="cos-methodology-surface relative scroll-mt-20 overflow-hidden border-t border-border-subtle bg-bg-muted py-14 sm:py-16"
    >
      {/* Subtle precision drafting grid behind content */}
      <div aria-hidden="true" className="cos-methodology-grid pointer-events-none absolute inset-0" />

      <div className="relative mx-auto max-w-7xl px-5 sm:px-8">
        {/* Header Row + Architectural Count Seal */}
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <SectionIntro
            id="methodology-title"
            eyebrow={methodology.eyebrow}
            title={methodology.title}
            lead={methodology.lead}
          />

          <div className="cos-card-sheen inline-flex shrink-0 items-center divide-x divide-border-subtle self-start rounded-2xl border border-border-subtle bg-bg-surface/90 shadow-sm lg:self-end">
            <div className="flex items-baseline gap-2.5 px-5 py-3">
              <span className="font-mono text-lg font-bold tabular-nums text-fg-accent">
                {String(steps.length).padStart(2, '0')}
              </span>
              <span className="font-mono text-[11px] font-medium uppercase tracking-[0.14em] text-fg-muted">
                {methodology.pipelineCountLabel}
              </span>
            </div>
            <div className="flex items-baseline gap-2.5 px-5 py-3">
              <span className="font-mono text-lg font-bold tabular-nums text-fg-primary">
                {String(methodology.classes.length).padStart(2, '0')}
              </span>
              <span className="font-mono text-[11px] font-medium uppercase tracking-[0.14em] text-fg-muted">
                {methodology.classesCountLabel}
              </span>
            </div>
          </div>
        </div>

        {/* Band 1: Architectural 5-Stage Scientific Pipeline Track */}
        <div className="cos-card-sheen mt-10 overflow-hidden rounded-2xl border border-border-subtle bg-bg-surface/95 shadow-card sm:mt-12">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle bg-bg-elevated/45 px-5 py-3.5 sm:px-6">
            <div className="flex items-center gap-2.5">
              <span aria-hidden="true" className="h-2 w-2 rounded-full bg-accent" />
              <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-primary">
                {methodology.pipelineLabel}
              </h3>
            </div>
            <div className="flex items-center gap-3 font-mono text-[11px] text-fg-muted">
              <span className="hidden sm:inline">{methodology.pipelineMeta}</span>
              <span className="rounded-full border border-border-subtle bg-bg-surface px-2.5 py-0.5 tabular-nums text-fg-accent">
                {`${String(activeStep + 1).padStart(2, '0')} / ${String(steps.length).padStart(2, '0')}`}
              </span>
            </div>
          </div>

          {/* Continuous animated chain-of-custody progress bar */}
          <div aria-hidden="true" className="h-0.5 w-full bg-border-subtle/70">
            <div
              className="h-full bg-accent transition-[width] duration-300 ease-out"
              style={{ width: `${progressPct}%` }}
            />
          </div>

          <ol className="grid grid-cols-1 divide-y divide-border-subtle sm:grid-cols-2 lg:grid-cols-5 lg:divide-x lg:divide-y-0">
            {steps.map((step, i) => {
              const Icon = PIPELINE_ICONS[step.id] || SolarFingerprint;
              const isTerminal = i === steps.length - 1;
              const isReached = i <= activeStep;
              const isSelected = i === activeStep;

              return (
                <li key={step.id} className="relative flex">
                  <button
                    type="button"
                    onClick={() => setActiveStep(i)}
                    onMouseEnter={() => setActiveStep(i)}
                    aria-pressed={isSelected}
                    className={`focus-ring-standard group relative flex min-h-[44px] w-full flex-col justify-between gap-4 p-5 text-left transition-colors duration-200 sm:p-6 ${
                      isTerminal && isReached
                        ? 'bg-gradient-aurora'
                        : isSelected
                          ? 'bg-bg-elevated/70'
                          : 'hover:bg-bg-elevated/40'
                    }`}
                  >
                    <div className="flex w-full items-center justify-between gap-3">
                      <IconWell
                        size="sm"
                        tone={isTerminal || isSelected ? 'emerald' : 'neutral'}
                        className={isReached ? 'opacity-100' : 'opacity-70'}
                      >
                        <Icon size={18} />
                      </IconWell>

                      <span
                        className={`inline-flex h-6 min-w-6 items-center justify-center rounded-full border px-2 font-mono text-[10px] font-bold tabular-nums transition-colors duration-200 ${
                          isTerminal && isReached
                            ? 'border-accent bg-accent text-fg-inverse'
                            : isSelected
                              ? 'border-accent/60 bg-accent/15 text-fg-accent'
                              : isReached
                                ? 'border-border-strong bg-bg-elevated text-fg-primary'
                                : 'border-border-subtle bg-bg-muted text-fg-muted'
                        }`}
                      >
                        {String(i + 1).padStart(2, '0')}
                      </span>
                    </div>

                    <div className="flex flex-col gap-1.5">
                      <span
                        className={`font-display text-sm font-bold tracking-tight transition-colors duration-200 ${
                          isTerminal && isReached ? 'text-fg-accent' : 'text-fg-primary'
                        }`}
                      >
                        {step.name}
                      </span>
                      <span className="text-xs leading-relaxed text-fg-secondary">{step.body}</span>
                    </div>
                  </button>

                  {/* Directional connector node bridging desktop stages cleanly */}
                  {i < steps.length - 1 && (
                    <span
                      aria-hidden="true"
                      className={`pointer-events-none absolute -right-3 top-1/2 z-10 hidden h-6 w-6 -translate-y-1/2 items-center justify-center rounded-full border transition-colors duration-200 lg:flex ${
                        i < activeStep
                          ? 'border-accent/50 bg-bg-surface text-fg-accent shadow-sm'
                          : 'border-border-subtle bg-bg-surface text-fg-muted'
                      }`}
                    >
                      <SolarChevronRight size={11} />
                    </span>
                  )}
                </li>
              );
            })}
          </ol>
        </div>

        {/* Band 2: Data Classes Spec Matrix (7 cols) + Governance & References Stack (5 cols) */}
        <div className="mt-8 grid grid-cols-1 gap-6 lg:mt-10 lg:grid-cols-12 lg:items-stretch lg:gap-8">
          {/* Left 7 Cols: Framed Provenance Taxonomy Ledger */}
          <div className="cos-card-sheen flex flex-col overflow-hidden rounded-2xl border border-border-subtle bg-bg-surface/95 shadow-card lg:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle bg-bg-elevated/45 px-5 py-3.5 sm:px-6">
              <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-primary">
                {methodology.classesLabel}
              </h3>
              <span className="font-mono text-[11px] text-fg-muted">{methodology.classesMeta}</span>
            </div>

            <dl className="flex flex-1 flex-col divide-y divide-border-subtle">
              {methodology.classes.map((item) => {
                const toneVar = CLASS_TONE_VAR[item.id] || CLASS_TONE_VAR.verified;
                const isExternal = item.id === 'verified';
                const isSynthetic = item.id === 'synthetic';
                const isActive = activeClass === item.id;

                return (
                  <div
                    key={item.id}
                    data-data-class={item.id}
                    style={{ '--prov-tone': toneVar }}
                    onMouseEnter={() => setActiveClass(item.id)}
                    onMouseLeave={() => setActiveClass(null)}
                    className={`group relative grid flex-1 grid-cols-[1.25rem_1fr] items-start gap-x-4 gap-y-1.5 px-5 py-4 transition-colors duration-200 sm:grid-cols-[1.25rem_14.5rem_1fr] sm:px-6 ${
                      isActive ? 'bg-bg-elevated/55' : 'hover:bg-bg-elevated/35'
                    }`}
                  >
                    {/* Left provenance accent rail */}
                    <span
                      aria-hidden="true"
                      className={`cos-prov-rail absolute bottom-0 left-0 top-0 w-0.5 transition-opacity duration-200 ${
                        isActive ? 'opacity-100' : 'opacity-35 group-hover:opacity-90'
                      }`}
                    />

                    {/* Luminous provenance jewel swatch */}
                    <span className="mt-1 flex h-4 w-4 items-center justify-center" aria-hidden="true">
                      <span
                        className={`h-2.5 w-2.5 rounded-full transition-transform duration-200 group-hover:scale-110 ${
                          isExternal
                            ? 'cos-prov-swatch-external'
                            : `cos-prov-swatch ${isSynthetic ? 'opacity-70' : ''}`
                        }`}
                      />
                    </span>

                    {/* Class name + understated scope chip */}
                    <dt className="flex flex-col items-start gap-1.5">
                      <span className="font-display text-sm font-bold leading-snug text-fg-primary">
                        {item.name}
                      </span>
                      <span
                        className={`inline-flex items-center rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] ${
                          isExternal
                            ? 'border-border-strong/70 bg-bg-elevated/60 text-fg-secondary'
                            : 'cos-prov-chip'
                        }`}
                      >
                        {item.scope}
                      </span>
                    </dt>

                    {/* Description */}
                    <dd className="col-start-2 text-sm leading-relaxed text-fg-secondary sm:col-start-3">
                      {item.body}
                    </dd>
                  </div>
                );
              })}
            </dl>
          </div>

          {/* Right 5 Cols: AI Role, Uncertainty & Boundaries, Technical Reference Directory */}
          <div className="flex flex-col gap-5 lg:col-span-5">
            {/* Card 1: Where AI fits */}
            <article className="cos-card-sheen card-glow-hover group relative overflow-hidden rounded-2xl border border-border-subtle bg-bg-surface p-6 shadow-card">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3.5">
                  <StudioIcon name="ai-processor" size="md" />
                  <div>
                    <h3 className="font-display text-lg font-bold tracking-tight text-fg-primary">
                      {methodology.aiTitle}
                    </h3>
                    <span className="mt-1 inline-flex items-center rounded-full border border-border-strong/60 bg-bg-elevated/70 px-2.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-fg-accent">
                      {methodology.aiBadge}
                    </span>
                  </div>
                </div>
              </div>

              <p className="mt-4 text-sm leading-relaxed text-fg-secondary">{methodology.aiBody}</p>

              <div className="mt-5 grid grid-cols-1 gap-3 border-t border-border-subtle pt-4 sm:grid-cols-2">
                <div className="flex items-start gap-2 rounded-xl border border-border-subtle bg-bg-muted/60 p-3">
                  <SolarCheckCircle size={16} className="mt-0.5 text-fg-accent" />
                  <div className="min-w-0">
                    <span className="block font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-fg-muted">
                      {methodology.aiAllowedLabel}
                    </span>
                    <span className="mt-0.5 block text-xs font-semibold text-fg-primary">
                      {methodology.aiAllowedValue}
                    </span>
                  </div>
                </div>
                <div className="flex items-start gap-2 rounded-xl border border-border-subtle bg-bg-muted/60 p-3">
                  <SolarShieldWarning size={16} className="mt-0.5 text-fg-muted" />
                  <div className="min-w-0">
                    <span className="block font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-fg-muted">
                      {methodology.aiBlockedLabel}
                    </span>
                    <span className="mt-0.5 block text-xs font-semibold text-fg-primary">
                      {methodology.aiBlockedValue}
                    </span>
                  </div>
                </div>
              </div>
            </article>

            {/* Card 2: Uncertainty and boundaries */}
            <article className="cos-card-sheen card-glow-hover group relative overflow-hidden rounded-2xl border border-border-subtle bg-bg-surface bg-gradient-aurora p-6 shadow-card">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3.5">
                  <StudioIcon name="uncertainty-calculator" size="md" />
                  <div>
                    <h3 className="font-display text-lg font-bold tracking-tight text-fg-primary">
                      {methodology.uncertaintyTitle}
                    </h3>
                    <span className="mt-1 inline-flex items-center rounded-full border border-secondary-accent/40 bg-secondary-accent/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-fg-primary">
                      {methodology.uncertaintyBadge}
                    </span>
                  </div>
                </div>
              </div>

              <p className="mt-4 text-sm leading-relaxed text-fg-secondary">
                {methodology.uncertaintyBody}
              </p>

              <div className="mt-5 grid grid-cols-1 gap-3 border-t border-border-subtle pt-4 sm:grid-cols-2">
                <div className="rounded-xl border border-border-subtle bg-bg-surface/75 p-3">
                  <span className="block font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-fg-muted">
                    {methodology.uncertaintyMethodLabel}
                  </span>
                  <span className="mt-0.5 block text-xs font-semibold text-fg-primary">
                    {methodology.uncertaintyMethodValue}
                  </span>
                </div>
                <div className="rounded-xl border border-border-subtle bg-bg-surface/75 p-3">
                  <span className="block font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-fg-muted">
                    {methodology.uncertaintyAssuranceLabel}
                  </span>
                  <span className="mt-0.5 block text-xs font-semibold text-fg-primary">
                    {methodology.uncertaintyAssuranceValue}
                  </span>
                </div>
              </div>
            </article>

            {/* Card 3: Technical References Directory */}
            <nav
              aria-label={methodology.docsLabel}
              className="cos-card-sheen mt-auto overflow-hidden rounded-2xl border border-border-subtle bg-bg-surface/95 shadow-card"
            >
              <div className="border-b border-border-subtle bg-bg-elevated/45 px-5 py-3">
                <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-fg-muted">
                  {methodology.docsLabel}
                </span>
              </div>
              <ul className="divide-y divide-border-subtle">
                {methodology.links.map((link) => {
                  const LinkIcon = DOC_ICONS[link.href] || SolarBook;
                  return (
                    <li key={link.href}>
                      <Link
                        href={link.href}
                        className="focus-ring-standard group flex min-h-[48px] items-center justify-between gap-3 px-5 py-3 text-sm font-semibold text-fg-primary transition-colors duration-200 hover:bg-bg-elevated/55 hover:text-fg-accent"
                      >
                        <span className="flex min-w-0 items-center gap-3">
                          <span
                            aria-hidden="true"
                            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border-subtle bg-bg-muted/80 text-fg-muted transition-colors duration-200 group-hover:border-accent/40 group-hover:text-fg-accent"
                          >
                            <LinkIcon size={16} />
                          </span>
                          <span className="leading-snug">{link.label}</span>
                        </span>
                        <span
                          aria-hidden="true"
                          className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-border-subtle bg-bg-muted/60 text-fg-muted transition-[transform,border-color,color] duration-200 group-hover:translate-x-0.5 group-hover:border-accent/45 group-hover:text-fg-accent"
                        >
                          <SolarArrowRight size={14} />
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </nav>
          </div>
        </div>
      </div>
    </section>
  );
}
