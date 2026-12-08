'use client';

import React from 'react';
import Link from 'next/link';
import { PageHeader } from '../../components/ui/PageHeader';
import { Badge } from '../../components/ui/Badge';

const Careers = () => {
  return (
    <div className="pt-12 pb-8 sm:pt-16 sm:pb-12 min-h-[80dvh] flex flex-col items-center noise-overlay">
      <div className="max-w-4xl w-full mx-auto px-6 lg:px-12">
        <PageHeader
          title="Careers"
          description="Explore the engineering, climate-accounting, and research work behind CarbonOS."
          badge={<Badge variant="emerald">COMPANY</Badge>}
          align="center"
        />

        <div className="bg-bg-canvas registry-border p-8 md:p-12 rounded-[2rem] shadow-[0_0_30px_rgba(0,200,83,0.05)] mt-12 space-y-8">
          <div>
            <h2 className="font-sans font-bold text-2xl text-registry mb-4 flex items-center">
              <span className="w-2 h-2 rounded-full bg-emerald mr-3"></span>
              No Confirmed Vacancies Published
            </h2>
            <p className="font-sans text-mist text-base leading-relaxed">
              There are currently no verified open job listings or application channels published on this site.
              Roles are listed only after responsibilities, terms, and an active hiring channel are confirmed.
              This page does not collect CVs or personal data.
            </p>
          </div>

          <div className="pt-4 border-t border-emerald/10 space-y-4">
            <h3 className="font-sans font-bold text-lg text-registry">Explore What We Build</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Link href="/technology" className="p-5 bg-bg-canvas border border-emerald/10 hover:border-emerald/40 rounded-xl transition-colors block">
                <div className="font-sans font-bold text-registry text-base">Architecture</div>
                <div className="font-sans text-xs text-mist mt-1">Inspect the dMRV &amp; ESG system boundaries.</div>
              </Link>
              <Link href="/company/framework-docs" className="p-5 bg-bg-canvas border border-emerald/10 hover:border-emerald/40 rounded-xl transition-colors block">
                <div className="font-sans font-bold text-registry text-base">Standards &amp; Scope</div>
                <div className="font-sans text-xs text-mist mt-1">Review GHG Protocol, Verra &amp; Article 6 scope.</div>
              </Link>
              <Link href="/company/api-docs" className="p-5 bg-bg-canvas border border-emerald/10 hover:border-emerald/40 rounded-xl transition-colors block">
                <div className="font-sans font-bold text-registry text-base">API Guide</div>
                <div className="font-sans text-xs text-mist mt-1">Inspect authenticated ESG &amp; dMRV endpoints.</div>
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Careers;
