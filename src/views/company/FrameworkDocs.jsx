'use client';

import React from 'react';
import Link from 'next/link';
import { PageHeader } from '../../components/ui/PageHeader';
import { Badge } from '../../components/ui/Badge';

const FRAMEWORKS = [
  {
    name: 'GHG Protocol Corporate Standard & Scope 2 Guidance',
    status: 'Implemented in deterministic ledger calculations',
    note: 'Supports separate Scope 1, Scope 2 location-based, Scope 2 market-based, and Scope 3 accounting with explicit factor citations and unit normalization.',
  },
  {
    name: 'IPCC 2006 Guidelines for National GHG Inventories',
    status: 'Reference methodology (partial local corpus)',
    note: 'Used as scientific reference for fuel combustion and uncertainty propagation. Verbatim external PDFs must be supplied by the deployment operator.',
  },
  {
    name: 'UNFCCC Paris Agreement Article 6.2 & JCM Templates',
    status: 'Sandbox schema prototype only',
    note: 'Data structures for BTR tables and corresponding adjustments are modeled in software. CarbonOS is not an official government or UNFCCC registry.',
  },
  {
    name: 'Verra VM0047 / VM0033 / VM0044 dMRV Modules',
    status: 'Research prototype — not VVB accredited',
    note: 'Remote-sensing and biochar modules implement research calculation paths and require calibrated local field data and accredited VVB review before any credit claim.',
  },
];

const FrameworkDocs = () => {
  return (
    <div className="pt-12 pb-8 sm:pt-16 sm:pb-12 min-h-[80dvh] flex flex-col items-center noise-overlay">
      <div className="max-w-4xl w-full mx-auto px-6 lg:px-12">
        <PageHeader
          title="Framework & Methodology Scope"
          description="Transparent mapping of accounting standards implemented in CarbonOS versus external regulatory processes."
          badge={<Badge variant="neutral">METHODOLOGY SCOPE</Badge>}
          align="center"
        />

        <div className="bg-bg-canvas registry-border p-8 md:p-12 rounded-[2rem] shadow-[0_0_30px_rgba(0,200,83,0.05)] mt-12 space-y-6">
          <p className="font-sans text-mist text-sm leading-relaxed">
            CarbonOS implements software workflows inspired by international climate accounting frameworks. Software alignment does not constitute regulatory approval, Department of Environment authorization, Verra certification, or external assurance.
          </p>

          <div className="space-y-4">
            {FRAMEWORKS.map((fw) => (
              <div
                key={fw.name}
                className="p-5 bg-bg-surface border border-border-subtle rounded-xl space-y-1.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="font-sans font-bold text-base text-registry">{fw.name}</h2>
                  <span className="font-mono text-[10px] uppercase tracking-wider px-2.5 py-0.5 rounded bg-bg-elevated border border-border-subtle text-emerald">
                    {fw.status}
                  </span>
                </div>
                <p className="font-sans text-xs text-mist leading-relaxed">{fw.note}</p>
              </div>
            ))}
          </div>

          <div className="pt-4 border-t border-border-subtle flex flex-wrap gap-6 text-sm">
            <Link href="/platform/esg" className="text-emerald font-semibold underline underline-offset-4">
              Inspect ESG Accounting Workspace →
            </Link>
            <Link href="/company/api-docs" className="text-fg-secondary hover:text-fg-primary underline underline-offset-4">
              Read ESG API Guide →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

export default FrameworkDocs;
