'use client';

import React from 'react';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro, StatusChip, CtaLink } from '../MarketingPrimitives';
import { IconWell, SolarTable, SolarVault, SolarMapWave, SolarCertificate } from '../../ui/PremiumIcon';

const PILLAR_ICONS = {
  ledger: SolarTable,
  vault: SolarVault,
  atlas: SolarMapWave,
  reporting: SolarCertificate,
};

function PillarBadge({ id }) {
  const Icon = PILLAR_ICONS[id] || SolarCertificate;
  return (
    <IconWell size="lg" tone="emerald" className="group-hover:-translate-y-0.5">
      <Icon size={26} />
    </IconWell>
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
              className="group cos-reveal grid grid-cols-1 gap-8 border-b border-border-subtle py-10 lg:grid-cols-12 lg:gap-10"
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
                <PillarBadge id={pillar.id} />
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
