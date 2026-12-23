'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro } from '../MarketingPrimitives';

/** The proposition: five steps on one line, across on a wide screen and downwards on a phone. */
export default function EvidenceChain() {
  const { chain } = useMarketingCopy();
  return (
    <section id="platform" aria-labelledby="chain-title" className="scroll-mt-20 border-t border-border-subtle bg-bg-muted pt-14 sm:pt-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <SectionIntro id="chain-title" title={chain.title} lead={chain.lead} />
        <ol className="cos-chain mt-10 grid lg:grid-cols-5">
          {chain.steps.map((step) => (
            <li key={step.id} className="relative pb-8 pl-9 last:pb-0 lg:pb-0 lg:pl-0 lg:pr-8 lg:pt-9">
              <h3 className="font-display text-xl font-bold leading-none text-fg-primary">{step.name}</h3>
              <p className="mt-2 max-w-md text-base leading-relaxed text-fg-secondary">{step.body}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
