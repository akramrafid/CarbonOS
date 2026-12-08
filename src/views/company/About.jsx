'use client';

import React from 'react';
import { PageHeader } from '../../components/ui/PageHeader';
import { Badge } from '../../components/ui/Badge';

const About = () => {
  return (
    <div className="pt-12 pb-8 sm:pt-16 sm:pb-12 min-h-[80dvh] flex flex-col items-center noise-overlay">
      <div className="max-w-4xl w-full mx-auto px-6 lg:px-12">
        <PageHeader
          title="About CarbonOS (Carbon Zero BD)"
          description="Independent climate intelligence software for deterministic GHG accounting and digital MRV workflows in Bangladesh."
          badge={<Badge variant="neutral">COMPANY & SCOPE</Badge>}
          align="center"
        />

        <div className="bg-bg-canvas registry-border p-8 md:p-12 rounded-[2rem] shadow-[0_0_30px_rgba(0,200,83,0.05)] mt-12">
          <h2 className="font-sans font-bold text-2xl text-registry mb-6 flex items-center">
            <span className="w-2 h-2 rounded-full bg-emerald mr-3"></span>
            Our Mission & Product Boundaries
          </h2>
          <div className="space-y-6 font-sans text-mist text-base leading-relaxed">
            <p>
              CarbonOS is an independent software platform engineered to help Bangladeshi industrial, textile, manufacturing, and agricultural organizations structure activity evidence, perform deterministic Decimal-based GHG calculations, and prepare audit-ready dossiers for independent verification.
            </p>
            <p>
              CarbonOS is not a government agency, sovereign registry authority, or accredited Validation and Verification Body (VVB). Outputs produced in this software require independent third-party assurance before being used for regulatory filing or carbon credit issuance.
            </p>

            <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6 text-center">
              <div className="p-4 rounded-xl border border-border-subtle bg-bg-surface">
                <div className="font-mono text-xl text-registry mb-2">Decimal</div>
                <div className="font-sans text-xs text-mist">Deterministic GHG Calculation Engine</div>
              </div>
              <div className="p-4 rounded-xl border border-border-subtle bg-bg-surface">
                <div className="font-mono text-xl text-emerald mb-2">Dual-Control</div>
                <div className="font-sans text-xs text-mist">Segregated Reviewer &amp; Approver Gates</div>
              </div>
              <div className="p-4 rounded-xl border border-border-subtle bg-bg-surface">
                <div className="font-mono text-xl text-registry mb-2">Traceable</div>
                <div className="font-sans text-xs text-mist">Evidence-Linked Factor &amp; Provenance Ledger</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default About;
