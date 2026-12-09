'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { ArrowRight, ArrowUpRight, Minus, Plus } from 'lucide-react';
import { CtaLink } from '../MarketingPrimitives';
import {
  SECTOR_REFERENCE_PROFILES,
  SECTOR_REFERENCE_CATEGORIES,
  computeProfileScopeShares,
} from './sectorProfilesData';

/**
 * Sector Reference Profiles (Demo Data) — illustrative Scope 1, 2, and 3 operational
 * baselines modeled across Bangladesh enterprise sectors with expandable impact dossiers.
 */
export default function SectorReferenceProfiles() {
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [expandedId, setExpandedId] = useState(null);

  const filtered =
    selectedCategory === 'all'
      ? SECTOR_REFERENCE_PROFILES
      : SECTOR_REFERENCE_PROFILES.filter((p) => p.category === selectedCategory);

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
              DEMO DATA · ILLUSTRATIVE BANGLADESH SECTOR PROFILES
            </p>
            <h2
              id="sector-profiles-title"
              className="font-display text-3xl font-extrabold uppercase tracking-tight text-fg-primary sm:text-4xl lg:text-5xl"
            >
              SECTOR REFERENCE PROFILES
            </h2>
            <p className="max-w-2xl text-sm leading-relaxed text-fg-secondary sm:text-base">
              Explore illustrative Scope 1, 2, and 3 operational baselines modeled across electric
              mobility, student transit, circular jute biopolymers, and higher education campuses.
              Select any profile to expand its full-width operational impact dossier.
            </p>
          </div>
          <span className="font-mono text-xs uppercase tracking-wider text-fg-muted shrink-0">
            {filtered.length} PROFILES SHOWN
          </span>
        </div>

        {/* Category Filter Pills */}
        <div
          className="mt-8 flex flex-wrap items-center gap-2.5"
          role="group"
          aria-label="Filter reference client sectors"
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
                <span>{cat.label}</span>
                <span className="font-mono">({cat.count})</span>
              </button>
            );
          })}
        </div>

        {/* Hairline 3-Column Editorial Profile Grid */}
        <div className="mt-8 grid grid-cols-1 border-t border-l border-border-subtle md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((client) => {
            const cleanUrl = client.website
              .replace(/^https?:\/\/(www\.)?/, '')
              .replace(/\/$/, '')
              .toUpperCase();
            const isExpanded = expandedId === client.id;
            const scopes = computeProfileScopeShares(client);

            return (
              <article
                key={client.id}
                className={`flex flex-col justify-between border-r border-b border-border-subtle p-6 transition-colors ${
                  isExpanded
                    ? 'md:col-span-2 lg:col-span-3 bg-bg-surface'
                    : 'bg-bg-canvas hover:bg-bg-surface/60'
                }`}
              >
                <div>
                  {/* Card Top: Logo + Domain Link + Impact Toggle */}
                  <div className="flex items-start justify-between gap-3">
                    <div
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border-subtle p-1.5 ${
                        client.logoTheme === 'dark' ? 'bg-black' : 'bg-white'
                      }`}
                    >
                      <img
                        src={client.logo}
                        alt={`${client.name} logo`}
                        loading="lazy"
                        className="max-h-full max-w-full object-contain"
                      />
                    </div>

                    <div className="flex flex-wrap items-center justify-end gap-2">
                      <a
                        href={client.website}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 font-mono text-[11px] tracking-wide text-fg-muted hover:text-fg-accent transition-colors focus-ring-standard rounded px-1 py-0.5"
                        title={`Visit ${client.name} official website`}
                      >
                        <span>{cleanUrl}</span>
                        <ArrowUpRight size={12} aria-hidden="true" />
                      </a>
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
                        <span>{isExpanded ? 'Collapse' : 'Impact'}</span>
                        {isExpanded ? (
                          <Minus size={12} aria-hidden="true" />
                        ) : (
                          <Plus size={12} aria-hidden="true" />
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
                          HOW CARBONOS CREATES IMPACT
                        </p>
                        <p className="text-sm leading-relaxed text-fg-secondary">
                          Digitizes {client.sampleInvoiceType.toLowerCase()} across{' '}
                          <strong className="text-fg-primary">
                            {client.facilities.length} facility nodes
                          </strong>{' '}
                          using{' '}
                          <strong className="text-fg-primary">{client.reportingStandard}</strong>.
                          Every activity intake ({client.sampleInvoiceName}) is SHA-256 digested and
                          reviewed by {client.assignedAuditor}.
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
                            MODELED SCOPE 1–3 FOOTPRINT (DEMO DATA)
                          </p>
                          <div className="space-y-2.5">
                            {[
                              { label: `Scope 1 (${scopes.scope1} tCO₂e)`, pct: scopes.s1Pct },
                              { label: `Scope 2 (${scopes.scope2} tCO₂e)`, pct: scopes.s2Pct },
                              { label: `Scope 3 (${scopes.scope3} tCO₂e)`, pct: scopes.s3Pct },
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
                            <span>Inspect Baseline in SaaS</span>
                            <ArrowRight size={14} aria-hidden="true" />
                          </Link>
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* Card Footer */}
                <div className="mt-6 border-t border-border-subtle pt-4 space-y-1.5 font-mono text-[11px] uppercase tracking-wide">
                  <p className="text-fg-muted leading-snug">
                    {client.facilities.length} ACTIVE SITES · {client.reportingStandard}
                  </p>
                  <p className="tabular-nums text-fg-secondary">
                    <span className="font-semibold text-fg-accent">
                      {client.activeInsets.toLocaleString()} tCO₂e
                    </span>{' '}
                    DEMO BASELINE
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
              Onboard Your Enterprise ESG Inventory in 24 Hours
            </p>
            <p className="mt-0.5 font-mono text-[11px] uppercase tracking-wider text-fg-muted">
              AUTOMATED PDF UTILITY INVOICE EXTRACTION AND DOE GAZETTE ALIGNMENT
            </p>
          </div>
          <CtaLink href="/platform/saas-dashboard" variant="primary" className="shrink-0">
            Explore Client Dashboard
          </CtaLink>
        </div>
      </div>
    </section>
  );
}
