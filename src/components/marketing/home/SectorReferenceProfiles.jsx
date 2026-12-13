'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import {
  StudioIcon,
  SolarArrowRight,
  SolarMinusCircle,
  SolarAddCircle,
} from '../../ui/PremiumIcon';
import { useTranslation } from 'react-i18next';
import { CtaLink } from '../MarketingPrimitives';
import { fillTemplate, useMarketingCopy } from '../useMarketingCopy';
import {
  SECTOR_REFERENCE_PROFILES,
  SECTOR_REFERENCE_CATEGORIES,
  computeProfileScopeShares,
  localizeProfile,
} from './sectorProfilesData';

const PROFILE_STUDIO_ICONS = {
  'ev-assembler': 'sector-ev-scooter',
  'fashion-marketplace': 'sector-fashion',
  'vehicle-rental-fleet': 'sector-fleet-wheel',
  'university-campus': 'sector-university',
  'school-transport': 'sector-school-bus',
  'urban-delivery-fleet': 'sector-delivery-truck',
  'jute-biopolymer-mill': 'sector-circular-jute',
};

const CATEGORY_STUDIO_ICONS = {
  mobility: 'sector-delivery-truck',
  circular: 'sector-circular-jute',
  education: 'sector-university',
  fashion: 'sector-fashion',
};

/**
 * Sector Reference Profiles (Demo Data) — illustrative Scope 1, 2, and 3 operational baselines for generic
 * Bangladesh sector archetypes (not real organisations), with expandable impact dossiers.
 */
export default function SectorReferenceProfiles() {
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [expandedId, setExpandedId] = useState(null);
  const { i18n } = useTranslation();
  const copy = useMarketingCopy().sectorProfiles;

  const filtered = (
    selectedCategory === 'all'
      ? SECTOR_REFERENCE_PROFILES
      : SECTOR_REFERENCE_PROFILES.filter((p) => p.category === selectedCategory)
  ).map((p) => localizeProfile(p, i18n.language));

  return (
    <section
      id="sector-profiles"
      aria-labelledby="sector-profiles-title"
      className="scroll-mt-20 border-t border-border-subtle bg-bg-canvas py-14 sm:py-16"
    >
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        {/* Header Row */}
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div className="max-w-4xl space-y-3">
            <p className="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-fg-accent">
              {copy.eyebrow}
            </p>
            <h2
              id="sector-profiles-title"
              className="font-display text-3xl font-extrabold uppercase tracking-tight text-fg-primary sm:text-4xl lg:text-5xl"
            >
              {copy.title}
            </h2>
            <p className="max-w-2xl text-sm leading-relaxed text-fg-secondary sm:text-base">
              {copy.intro}
            </p>
          </div>
          <span className="font-mono text-xs uppercase tracking-wider text-fg-muted shrink-0">
            {fillTemplate(copy.shown, { count: filtered.length })}
          </span>
        </div>

        {/* Category Filter Pills */}
        <div
          className="mt-8 flex flex-wrap items-center gap-2.5"
          role="group"
          aria-label={copy.filterLabel}
        >
          {SECTOR_REFERENCE_CATEGORIES.map((cat) => {
            const isActive = selectedCategory === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                aria-pressed={isActive}
                onClick={() => {
                  setSelectedCategory(cat.id);
                  setExpandedId(null);
                }}
                className={`inline-flex min-h-[44px] items-center gap-1.5 rounded-full border px-4 py-2 text-xs font-semibold transition-colors cursor-pointer focus-ring-standard ${
                  isActive
                    ? 'border-accent bg-accent text-fg-inverse'
                    : 'border-border-strong bg-bg-surface text-fg-primary hover:border-fg-primary hover:bg-fg-primary/5'
                }`}
              >
                <span>{copy.categories[cat.id] ?? cat.label}</span>
                <span className="font-mono">({cat.count})</span>
              </button>
            );
          })}
        </div>

        {/* Hairline 3-Column Editorial Profile Grid */}
        <div className="mt-8 grid grid-cols-1 border-t border-l border-border-subtle md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((client) => {
            const studioName =
              PROFILE_STUDIO_ICONS[client.id] ?? CATEGORY_STUDIO_ICONS[client.category] ?? 'sector-delivery-truck';
            const isExpanded = expandedId === client.id;
            const scopes = computeProfileScopeShares(client);

            return (
              <article
                key={client.id}
                className={`group flex flex-col justify-between border-r border-b border-border-subtle p-6 transition-colors ${
                  isExpanded
                    ? 'md:col-span-2 lg:col-span-3 bg-bg-surface'
                    : 'bg-bg-canvas hover:bg-bg-surface/60'
                }`}
              >
                <div>
                  {/* Card Top: Studio 3D Sector Medallion + Illustrative Tag + Impact Toggle */}
                  <div className="flex items-start justify-between gap-3">
                    <StudioIcon name={studioName} size="md" />

                    <div className="flex flex-wrap items-center justify-end gap-2">
                      <span className="font-mono text-[11px] uppercase tracking-wide text-fg-muted">{copy.illustrative}</span>
                      <button
                        type="button"
                        aria-expanded={isExpanded}
                        onClick={() => setExpandedId((prev) => (prev === client.id ? null : client.id))}
                        className={`inline-flex min-h-[36px] items-center gap-1 rounded-full border px-3 py-1 font-mono text-[11px] font-semibold uppercase tracking-wider transition-colors cursor-pointer focus-ring-standard ${
                          isExpanded
                            ? 'border-accent bg-accent text-fg-inverse'
                            : 'border-border-strong bg-bg-surface text-fg-primary hover:border-accent hover:text-fg-accent'
                        }`}
                      >
                        <span>{isExpanded ? copy.collapse : copy.impact}</span>
                        {isExpanded ? (
                          <SolarMinusCircle size={15} aria-hidden="true" />
                        ) : (
                          <SolarAddCircle size={15} aria-hidden="true" />
                        )}
                      </button>
                    </div>
                  </div>

                  {/* Organization Identity */}
                  <div className="mt-5">
                    <h3 className="font-display text-lg font-bold tracking-tight text-fg-primary">
                      {client.name}
                    </h3>
                    <p className="mt-1 font-mono text-[11px] uppercase tracking-wider text-fg-muted">
                      {client.sector}
                    </p>
                  </div>

                  <p className="mt-3 font-mono text-[11px] uppercase tracking-wide text-fg-muted">
                    {client.headquarters}
                  </p>
                  <p className="mt-2.5 text-xs leading-relaxed text-fg-secondary sm:text-sm">
                    {client.sustainabilityHighlight}
                  </p>

                  {/* Full-Width Expanded Operational Impact Dossier */}
                  {isExpanded && (
                    <div className="mt-6 grid grid-cols-1 gap-6 border-t border-border-subtle pt-6 lg:grid-cols-2">
                      <div className="space-y-3">
                        <p className="font-mono text-[11px] font-semibold uppercase tracking-widest text-fg-accent">
                          {copy.howTitle}
                        </p>
                        <p className="text-sm leading-relaxed text-fg-secondary">
                          {fillTemplate(copy.howBody, {
                            invoiceType: client.sampleInvoiceType.toLowerCase(),
                            count: client.facilities.length,
                            standard: client.reportingStandard,
                            invoiceName: client.sampleInvoiceName,
                            role: client.reviewerRole,
                          })}
                        </p>
                        <ul className="space-y-1.5 font-mono text-xs text-fg-primary">
                          {client.facilities.map((fac) => (
                            <li
                              key={fac.name}
                              className="flex items-center justify-between gap-2 border-b border-border-subtle/60 pb-1.5"
                            >
                              <span>{fac.name}</span>
                              <span className="text-fg-muted">({fac.location})</span>
                            </li>
                          ))}
                        </ul>
                      </div>

                      <div className="flex flex-col justify-between space-y-4">
                        <div className="space-y-3">
                          <p className="font-mono text-[11px] font-semibold uppercase tracking-widest text-fg-accent">
                            {copy.footprintTitle}
                          </p>
                          <div className="space-y-2.5">
                            {[
                              { label: fillTemplate(copy.scopeRow, { n: 1, value: scopes.scope1 }), pct: scopes.s1Pct },
                              { label: fillTemplate(copy.scopeRow, { n: 2, value: scopes.scope2 }), pct: scopes.s2Pct },
                              { label: fillTemplate(copy.scopeRow, { n: 3, value: scopes.scope3 }), pct: scopes.s3Pct },
                            ].map((row) => (
                              <div key={row.label} className="space-y-1">
                                <div className="flex items-center justify-between font-mono text-xs text-fg-secondary">
                                  <span>{row.label}</span>
                                  <span className="tabular-nums text-fg-primary">{row.pct}%</span>
                                </div>
                                <div className="h-2 w-full overflow-hidden rounded-full bg-bg-muted">
                                  <div
                                    className="h-full rounded-full bg-accent transition-all duration-300"
                                    style={{ width: `${row.pct}%` }}
                                  />
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>

                        <div>
                          <Link
                            href="/platform/saas-dashboard"
                            className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-accent bg-accent px-5 py-2 text-xs font-semibold text-fg-inverse hover:bg-accent-hover transition-colors focus-ring-standard"
                          >
                            <span>{copy.openWorkspace}</span>
                            <SolarArrowRight size={16} aria-hidden="true" />
                          </Link>
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* Card Footer */}
                <div className="mt-6 border-t border-border-subtle pt-4 space-y-1.5 font-mono text-[11px] uppercase tracking-wide">
                  <p className="text-fg-muted leading-snug">
                    {fillTemplate(copy.sites, { count: client.facilities.length, standard: client.reportingStandard })}
                  </p>
                  <p className="tabular-nums text-fg-secondary">
                    {/* normal-case: an uppercase "TCO₂E" misreads the tonne unit */}
                    <span className="font-semibold text-fg-accent normal-case">
                      {scopes.total.toLocaleString()} tCO₂e
                    </span>{' '}
                    {copy.modelled}
                  </p>
                </div>
              </article>
            );
          })}
        </div>

        {/* Bottom Onboarding CTA Row */}
        <div className="mt-8 flex flex-col gap-4 border-t border-border-subtle pt-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="font-display text-sm font-bold text-fg-primary sm:text-base">
              {copy.ctaTitle}
            </p>
            <p className="mt-0.5 font-mono text-[11px] uppercase tracking-wider text-fg-muted">
              {copy.ctaSteps}
            </p>
          </div>
          <CtaLink href="/platform/saas-dashboard" variant="primary" className="shrink-0">
            {copy.ctaButton}
          </CtaLink>
        </div>
      </div>
    </section>
  );
}
