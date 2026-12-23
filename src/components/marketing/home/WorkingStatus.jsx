'use client';

import React from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro } from '../MarketingPrimitives';
import { StatusChip } from '../../ui/StatusChip';

const TONE = { works: 'info', trial: 'waiting', absent: 'neutral' };

// How each kind of number is drawn, here and in the charts of the workspace: solid, solid with its points, a dashed
// line inside its range, hatched, and a gap.
const SAMPLE = {
  measured: <path d="M2 12h60" className="stroke-current" strokeWidth="3" />,
  calculated: <g><path d="M2 12h60" className="stroke-current" strokeWidth="2" />{[12, 32, 52].map((x) => <circle key={x} cx={x} cy="12" r="4" className="fill-current" />)}</g>,
  modelled: <g><path d="M2 5h60v14H2z" className="fill-current opacity-20" /><path d="M2 12h60" className="stroke-current" strokeWidth="2" strokeDasharray="6 5" /></g>,
  synthetic: <g className="stroke-current" strokeWidth="1.5"><path d="M2 4h60v16H2z" fill="none" />{[10, 20, 30, 40, 50, 60].map((x) => <path key={x} d={`M${x} 4 ${x - 8} 20`} />)}</g>,
  missing: <g className="stroke-current" strokeWidth="3"><path d="M2 12h16M46 12h16" /><path d="M24 6v12M40 6v12" strokeWidth="1.5" /></g>,
};

/** What works, from inference/capabilities.json, and how a number is to be read. `capabilities` comes from the server. */
export default function WorkingStatus({ capabilities }) {
  const { i18n } = useTranslation();
  const { status: text } = useMarketingCopy();
  const language = i18n.language === 'bn' ? 'bn' : 'en';
  return (
    <section id="status" aria-labelledby="status-title" className="scroll-mt-20 border-t border-border-subtle bg-bg-canvas py-14 sm:py-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <SectionIntro id="status-title" title={text.title} lead={text.lead} />
        <div className="mt-10 grid gap-x-12 gap-y-8 lg:grid-cols-3">
          {text.groups.map((group) => {
            const members = capabilities.filter((c) => group.statuses.includes(c.status));
            return (
              <div key={group.id} data-status-group={group.id} className="border-t-2 border-border-strong pt-4">
                <h3 className="flex items-baseline justify-between gap-4">
                  <StatusChip tone={TONE[group.id]} className="!whitespace-normal"><span className="font-display text-lg font-bold">{group.name}</span></StatusChip>
                  <span className="text-ui tabular-nums text-fg-secondary">{members.length}</span>
                </h3>
                <ul className="mt-3 text-ui leading-relaxed text-fg-secondary">
                  {members.map((c) => <li key={c.id} className="py-0.5">{c[language]}</li>)}
                </ul>
              </div>
            );
          })}
        </div>
        <Link href="/company/trust" className="mt-6 inline-flex min-h-[44px] items-center text-ui font-semibold text-fg-accent underline underline-offset-4 focus-ring-standard">{text.link}</Link>

        <h3 className="mt-10 font-display text-xl font-bold text-fg-primary">{text.readingTitle}</h3>
        <dl className="mt-5 grid gap-x-8 gap-y-5 sm:grid-cols-2 lg:grid-cols-5">
          {text.reading.map((kind) => (
            <div key={kind.id} className="grid grid-cols-[4.5rem_1fr] gap-x-4 lg:block">
              <dt className="contents lg:block">
                <svg viewBox="0 0 64 24" fill="none" aria-hidden="true" className="h-6 w-16 text-fg-accent">{SAMPLE[kind.id]}</svg>
                <span className="font-semibold text-fg-primary lg:mt-2 lg:block">{kind.name}</span>
              </dt>
              <dd className="col-start-2 mt-1 text-ui leading-relaxed text-fg-secondary">{kind.body}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}
