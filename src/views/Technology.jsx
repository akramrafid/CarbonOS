'use client';

import React from 'react';
import Link from 'next/link';
import { FileCheck, ShieldCheck, Layers, Satellite } from '@/components/ui/icons';
import { PageHeader } from '../components/ui/PageHeader';
import { DataProvenanceBadge } from '../components/ui/DataProvenanceBadge';
import { DEMO_PROVENANCE_CONTRACT } from '../lib/provenance';

const WORKFLOW_LAYERS = [
  {
    step: '01',
    title: 'Source Evidence & Local OCR',
    description:
      'Upload readable PDFs or images and retain source document references. Local Tesseract OCR extracts text without sending customer bills to external APIs unless explicitly configured.',
    Icon: FileCheck,
  },
  {
    step: '02',
    title: 'Human Review & Dual Control',
    description:
      'Contributors draft activity entries and factor selections. A separate authorized reviewer must approve entries and lock reporting periods.',
    Icon: ShieldCheck,
  },
  {
    step: '03',
    title: 'Deterministic Decimal Accounting',
    description:
      'Scope 1, Scope 2 (location and market separated), and Scope 3 totals use deterministic Python Decimal arithmetic with versioned factors—never LLM-invented numbers.',
    Icon: Layers,
  },
  {
    step: '04',
    title: 'Research Geospatial & dMRV Modules',
    description:
      'Satellite STAC ingestion, biomass estimation, and crop models are implemented as research prototypes and clearly labeled with provenance metadata. Calibrated field measurements and independent VVB audits remain required for credit issuance.',
    Icon: Satellite,
  },
];

const Technology = () => {
  return (
    <div className="bg-bg-canvas font-sans pt-12 pb-16 sm:pt-16">
      <section className="pb-12 px-4 sm:px-6 lg:px-8 bg-bg-surface border-b border-border-subtle">
        <div className="max-w-5xl mx-auto">
          <PageHeader
            badge={<DataProvenanceBadge contract={DEMO_PROVENANCE_CONTRACT} label="ARCHITECTURE & EXPLICIT LIMITS" />}
            title="Implemented Climate Software Architecture"
            description="Follow how source documents, human approvals, deterministic GHG math, and research remote-sensing modules work—and where current deployment boundaries sit."
            align="center"
            className="border-none mb-8 pb-0"
          />

          <aside
            aria-label="Current deployment status"
            className="rounded-2xl border border-amber-500/30 bg-amber-500/10 p-5 text-sm text-fg-primary"
          >
            <p className="font-semibold">Prototype with Explicit Operational Boundaries</p>
            <p className="mt-1.5 text-xs text-fg-secondary leading-relaxed">
              This page describes implemented software architecture and integration requirements. It is not a live infrastructure telemetry status page. No nationwide deployed IoT hardware fleet, issued carbon credits, or third-party certification is claimed here.
            </p>
          </aside>
        </div>
      </section>

      <section className="py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-5xl mx-auto grid grid-cols-1 md:grid-cols-2 gap-6">
          {WORKFLOW_LAYERS.map(({ step, title, description, Icon }) => (
            <article
              key={step}
              className="rounded-2xl border border-border-subtle bg-bg-surface p-6 space-y-3"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-emerald">LAYER {step}</span>
                <Icon className="w-5 h-5 text-emerald" aria-hidden="true" />
              </div>
              <h2 className="text-lg font-bold text-fg-primary">{title}</h2>
              <p className="text-sm text-fg-secondary leading-relaxed">{description}</p>
            </article>
          ))}
        </div>

        <div className="max-w-5xl mx-auto mt-10 flex flex-wrap gap-6 text-sm">
          <Link href="/platform/esg" className="text-emerald font-semibold underline underline-offset-4">
            Evaluate ESG Workspace →
          </Link>
          <Link href="/company/framework-docs" className="text-fg-secondary hover:text-fg-primary underline underline-offset-4">
            Review Methodology Scope →
          </Link>
          <Link href="/company/api-docs" className="text-fg-secondary hover:text-fg-primary underline underline-offset-4">
            Inspect ESG API Reference →
          </Link>
        </div>
      </section>
    </div>
  );
};

export default Technology;
