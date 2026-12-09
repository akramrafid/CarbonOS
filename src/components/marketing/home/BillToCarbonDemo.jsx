'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { SolarArrowLeft, SolarArrowRight, SolarShieldWarning } from '../../ui/PremiumIcon';
import { useMarketingCopy, fillTemplate } from '../useMarketingCopy';
import { useRovingTabs } from '../useRovingTabs';
import { SectionIntro, CtaLink } from '../MarketingPrimitives';
import { DataProvenanceBadge } from '../../ui/DataProvenanceBadge';
import { buildBillDemo, digestDemoInvoice, BILL_DEMO_STAGES } from '../../../lib/marketing/billToCarbon';
import DemoInvoice from './DemoInvoice';
import DemoStageDetail from './DemoStageDetail';

const TOTAL = BILL_DEMO_STAGES.length;
const STAGES_WITH_FIELD_LABELS = new Set(['evidence', 'review', 'calculate']);

function useInvoiceDigest(invoice) {
  const [digest, setDigest] = useState({ state: 'pending', value: null });
  useEffect(() => {
    let cancelled = false;
    // A browser without Web Crypto rejects inside the chain, so the panel says so instead of showing a fake digest.
    Promise.resolve()
      .then(() => digestDemoInvoice(invoice))
      .then((value) => !cancelled && setDigest({ state: 'ready', value }))
      .catch(() => !cancelled && setDigest({ state: 'unavailable', value: null }));
    return () => {
      cancelled = true;
    };
  }, [invoice]);
  return digest;
}

/**
 * Section 02: the interactive bill-to-carbon pipeline. Nine stages as an ARIA tablist (arrow keys, Home, End),
 * driven by buildBillDemo(), whose arithmetic is pinned to the Python engine by tests. Nothing is submitted or stored.
 */
export default function BillToCarbonDemo() {
  const { demo, common } = useMarketingCopy();
  const data = useMemo(() => buildBillDemo(), []);
  const digest = useInvoiceDigest(data.invoice);
  const { index, select, onKeyDown, tabRef } = useRovingTabs(TOTAL);

  const stage = BILL_DEMO_STAGES[index];
  const stageCopy = demo.stages[stage.id];
  const fieldHighlights = stage.evidence.filter((field) => field !== 'document');
  const counter = fillTemplate(demo.stageCounter, { current: index + 1, total: TOTAL });

  return (
    <section id="demo" aria-labelledby="demo-title" className="scroll-mt-20 border-y border-border-subtle bg-bg-muted py-14 sm:py-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <SectionIntro id="demo-title" eyebrow={demo.eyebrow} title={demo.title} lead={demo.lead} />
          <DataProvenanceBadge contract={data.provenance} label={common.demoBadge} size="md" className="self-start lg:self-end" />
        </div>

        <div className="mt-12">
          <div
            role="tablist"
            aria-label={demo.stageListLabel}
            aria-describedby="demo-keyboard-hint"
            onKeyDown={onKeyDown}
            className="cos-stage-track -mx-5 flex snap-x gap-1 overflow-x-auto px-5 pb-2 sm:-mx-8 sm:px-8 lg:mx-0 lg:grid lg:grid-cols-9 lg:overflow-visible lg:px-0"
          >
            {BILL_DEMO_STAGES.map((item, i) => {
              const selected = i === index;
              const done = i < index;
              return (
                <button
                  key={item.id}
                  ref={tabRef(i)}
                  type="button"
                  role="tab"
                  id={`demo-tab-${item.id}`}
                  aria-selected={selected}
                  aria-controls="demo-panel"
                  tabIndex={selected ? 0 : -1}
                  onClick={() => select(i)}
                  className={`group flex min-h-[56px] min-w-[7.5rem] snap-start flex-col items-start justify-end gap-1 border-t-[3px] px-2 pb-1 pt-2 text-left transition-colors focus-ring-standard lg:min-w-0 ${
                    selected ? 'border-accent' : done ? 'border-accent/45' : 'border-border-strong/50 hover:border-fg-muted'
                  }`}
                >
                  <span className={`font-mono text-[11px] font-semibold tabular-nums ${selected ? 'text-fg-accent' : 'text-fg-muted'}`}>
                    {String(i + 1).padStart(2, '0')}
                  </span>
                  <span className={`text-sm font-semibold leading-tight ${selected ? 'text-fg-primary' : 'text-fg-secondary group-hover:text-fg-primary'}`}>
                    {demo.stages[item.id].label}
                  </span>
                </button>
              );
            })}
          </div>
          <p id="demo-keyboard-hint" className="mt-2 text-xs text-fg-muted">{demo.keyboardHint}</p>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
          <div className="lg:col-span-5">
            <p className="mb-3 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">{demo.documentLabel}</p>
            <DemoInvoice
              invoice={data.invoice}
              labels={demo.invoice}
              fieldLabels={demo.fields}
              fieldBoxes={data.fieldBoxes}
              highlight={fieldHighlights}
              showLabels={STAGES_WITH_FIELD_LABELS.has(stage.id)}
              wholeDocument={stage.evidence.includes('document')}
              scanning={stage.id === 'preprocess'}
              note={demo.documentNote}
            />
          </div>

          <div
            role="tabpanel"
            id="demo-panel"
            aria-labelledby={`demo-tab-${stage.id}`}
            tabIndex={0}
            className="flex flex-col rounded-lg focus-ring-standard lg:col-span-7"
          >
            <div key={stage.id} className="cos-enter flex flex-1 flex-col gap-4">
              <p className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-accent">{counter}</p>
              <h3 className="font-display text-2xl font-bold leading-tight text-fg-primary sm:text-3xl">{stageCopy.title}</h3>
              <p className="max-w-2xl text-base leading-relaxed text-fg-secondary">{stageCopy.body}</p>
              <div className="pt-2">
                <DemoStageDetail stageId={stage.id} copy={stageCopy} fields={demo.fields} data={data} digest={digest} />
              </div>
            </div>

            <div className="mt-8 flex items-center justify-between gap-3 border-t border-border-subtle pt-5">
              <button
                type="button"
                onClick={() => select(index - 1)}
                disabled={index === 0}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-border-strong px-4 text-sm font-semibold text-fg-primary transition-colors hover:bg-fg-primary/5 disabled:cursor-not-allowed disabled:opacity-40 focus-ring-standard"
              >
                <SolarArrowLeft size={18} aria-hidden="true" />
                {demo.prev}
              </button>
              <p aria-live="polite" className="font-mono text-xs text-fg-muted tabular-nums">
                {counter}
                <span className="sr-only">: {stageCopy.title}</span>
              </p>
              <button
                type="button"
                onClick={() => select(index + 1)}
                disabled={index === TOTAL - 1}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-border-strong px-4 text-sm font-semibold text-fg-primary transition-colors hover:bg-fg-primary/5 disabled:cursor-not-allowed disabled:opacity-40 focus-ring-standard"
              >
                {demo.next}
                <SolarArrowRight size={18} aria-hidden="true" />
              </button>
            </div>
          </div>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-6 border-t border-border-strong/60 pt-8 lg:grid-cols-12">
          <div className="flex items-start gap-3 lg:col-span-8">
            <SolarShieldWarning size={22} aria-hidden="true" className="mt-0.5 shrink-0 text-secondary-accent" />
            <div>
              <h3 className="text-sm font-bold text-fg-primary">{demo.boundaryTitle}</h3>
              <p className="mt-1 text-sm leading-relaxed text-fg-secondary">{demo.boundaryBody}</p>
              <p className="mt-3 font-mono text-xs text-fg-muted" data-demo-result>
                {fillTemplate(demo.resultSummary, { tonnes: data.totals.scope2LocationTonnes })}
              </p>
            </div>
          </div>
          <div className="flex items-start lg:col-span-4 lg:justify-end">
            <CtaLink href="/platform/esg" variant="secondary">
              {demo.tryLive}
            </CtaLink>
          </div>
        </div>
      </div>
    </section>
  );
}
