'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro, StatusChip, CtaLink } from '../MarketingPrimitives';

// Small explanatory diagrams (decorative). Strokes use currentColor; accents use token classes.
function PillarGlyph({ id }) {
  const common = { viewBox: '0 0 120 80', className: 'h-20 w-28 text-border-strong', 'aria-hidden': true, focusable: 'false' };
  if (id === 'ledger') {
    return (
      <svg {...common}>
        {[14, 30, 46, 62].map((y) => (
          <line key={y} x1="8" x2="112" y1={y} y2={y} stroke="currentColor" strokeWidth="1.5" />
        ))}
        <rect x="8" y="35" width="104" height="14" rx="2" className="fill-accent/15 stroke-accent" strokeWidth="1.5" />
        <line x1="40" x2="40" y1="8" y2="70" stroke="currentColor" strokeWidth="1" strokeDasharray="2 3" />
        <line x1="84" x2="84" y1="8" y2="70" stroke="currentColor" strokeWidth="1" strokeDasharray="2 3" />
      </svg>
    );
  }
  if (id === 'vault') {
    return (
      <svg {...common}>
        <path d="M22 6h44l14 14v54H22z" fill="none" stroke="currentColor" strokeWidth="1.5" />
        {[28, 38, 48].map((y) => (
          <line key={y} x1="30" x2="70" y1={y} y2={y} stroke="currentColor" strokeWidth="1.5" />
        ))}
        <rect x="27" y="43" width="48" height="10" rx="1.5" className="fill-none stroke-accent" strokeWidth="2" />
        <path d="M75 48 H104" className="stroke-accent" strokeWidth="1.5" strokeDasharray="3 3" />
        <circle cx="106" cy="48" r="5" className="fill-accent" />
      </svg>
    );
  }
  if (id === 'atlas') {
    return (
      <svg {...common}>
        {[30, 22, 14].map((r) => (
          <ellipse key={r} cx="56" cy="42" rx={r * 1.5} ry={r} fill="none" stroke="currentColor" strokeWidth="1.2" />
        ))}
        <path d="M14 66 C 40 50, 60 58, 108 30" className="fill-none stroke-secondary-accent" strokeWidth="2" />
        <circle cx="62" cy="40" r="5" className="fill-accent" />
      </svg>
    );
  }
  return (
    <svg {...common}>
      {[16, 34, 52].map((y, i) => (
        <g key={y}>
          <rect x="14" y={y - 6} width="12" height="12" rx="2" fill="none" stroke="currentColor" strokeWidth="1.5" />
          {i < 2 ? (
            <path d={`M17 ${y} l3 3 l6 -7`} className="fill-none stroke-accent" strokeWidth="2" />
          ) : (
            <line x1="17" x2="23" y1={y} y2={y} className="stroke-secondary-accent" strokeWidth="2" />
          )}
          <line x1="34" x2={i < 2 ? 100 : 76} y1={y} y2={y} stroke="currentColor" strokeWidth="1.5" strokeDasharray={i < 2 ? undefined : '3 3'} />
        </g>
      ))}
    </svg>
  );
}

/** Section 03: four platform pillars as editorial rows, each capability with an honest status and a working route. */
export default function PlatformPillars() {
  const { platform, common } = useMarketingCopy();

  return (
    <section id="platform" aria-labelledby="platform-title" className="scroll-mt-20 bg-bg-canvas py-14 sm:py-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <SectionIntro id="platform-title" eyebrow={platform.eyebrow} title={platform.title} lead={platform.lead} />

        <ol className="mt-14 border-t border-border-strong">
          {platform.pillars.map((pillar, index) => (
            <li
              key={pillar.id}
              id={`pillar-${pillar.id}`}
              className="cos-reveal grid grid-cols-1 gap-8 border-b border-border-subtle py-10 lg:grid-cols-12 lg:gap-10"
            >
              <div className="flex flex-col gap-4 lg:col-span-4">
                <p className="font-mono text-xs font-semibold text-fg-muted tabular-nums">{String(index + 1).padStart(2, '0')}</p>
                <h3 className="font-display text-2xl font-bold text-fg-primary">{pillar.name}</h3>
                <p className="text-sm leading-relaxed text-fg-secondary">{pillar.summary}</p>
                <div className="pt-2">
                  <CtaLink href={pillar.route} variant="quiet" data-cta={`pillar-${pillar.id}`}>
                    {pillar.cta}
                  </CtaLink>
                </div>
              </div>
              <div className="hidden items-start lg:col-span-2 lg:flex">
                <PillarGlyph id={pillar.id} />
              </div>
              <ul className="flex flex-col divide-y divide-border-subtle lg:col-span-6">
                {pillar.capabilities.map((capability) => (
                  <li key={capability.text} className="flex flex-col gap-2 py-3 first:pt-0 sm:flex-row sm:items-start sm:justify-between sm:gap-6">
                    <span className="text-sm leading-relaxed text-fg-primary">{capability.text}</span>
                    <StatusChip status={capability.status} labels={common} />
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ol>

        <p className="mt-8 max-w-3xl text-xs leading-relaxed text-fg-muted">{platform.boundaryNote}</p>
      </div>
    </section>
  );
}
