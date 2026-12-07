'use client';

import React from 'react';
import Link from 'next/link';
import { PageHeader } from '../../components/ui/PageHeader';
import { Badge } from '../../components/ui/Badge';
// import CompanyPage from '../../components/CompanyPage'; // [COMMENTED OUT FOR PERSONAL REFERENCE]

export default function Trust() {
  return (
    <div className="pt-12 pb-8 sm:pt-16 sm:pb-12 min-h-[80dvh] flex flex-col items-center noise-overlay">
      <div className="max-w-4xl w-full mx-auto px-6 lg:px-12 space-y-8">
        <PageHeader
          title="Traceability you can inspect. A release state you can understand."
          description="CarbonOS is a working prototype for evidence-led Scope 1 and 2 reporting. These notes describe implemented controls and the decisions still required before a business pilot."
          badge={<Badge variant="emerald">TRUST & DATA</Badge>}
        />

        <div className="bg-bg-canvas registry-border p-6 md:p-10 rounded-3xl space-y-8 font-sans text-mist text-sm sm:text-base leading-relaxed">
          <section aria-labelledby="release-state">
            <h2 id="release-state" className="font-sans font-bold text-2xl text-registry">Current release state</h2>
            <p className="mt-3">The demo uses synthetic factory activity and custom sample factors. It establishes no customer results, independent assurance, official registry role, security certification, or commercial service-level agreement. Scope 3, scanned-invoice OCR, and automated regulatory filings are outside this demo.</p>
          </section>

          <section aria-labelledby="controls">
            <h2 id="controls" className="font-sans font-bold text-2xl text-registry">Controls in the working workflow</h2>
            <dl className="mt-4 divide-y divide-mist/20">
              {[
                ['Organization boundaries', 'The API derives access from authenticated organization membership and role permissions. Private document retrieval is scoped before an answer is generated.'],
                ['Separate review', 'The submitter cannot approve their own activity record. A calculation preparer cannot approve their own period lock. Demo persona switching simulates these different people.'],
                ['Traceable calculations', 'The ledger uses Decimal arithmetic, canonical units, versioned approved factors, and explicit exceptions. Missing evidence remains visible.'],
                ['Reproducible reports', 'A separate approver locks a report snapshot. Repeated CSV/JSON exports reproduce its stored content; a hash is not an external audit opinion.'],
                ['Visible AI boundaries', 'The assistant returns source references and method/model labels. Invalid generated evidence falls back to a labeled excerpt. Quote checks do not prove semantic correctness.'],
              ].map(([title, description]) => (
                <div key={title} className="grid gap-2 py-4 sm:grid-cols-[0.8fr_1.4fr]">
                  <dt className="font-semibold text-registry">{title}</dt>
                  <dd className="text-sm leading-relaxed">{description}</dd>
                </div>
              ))}
            </dl>
          </section>

          <section aria-labelledby="data-path">
            <h2 id="data-path" className="font-sans font-bold text-2xl text-registry">Where document data goes</h2>
            <ol className="mt-4 list-decimal space-y-3 pl-6">
              <li>Supported files are uploaded to the configured ESG service and indexed under the organization. Questions and responses can be recorded in its audit trail.</li>
              <li>Rules and local retrieval operate on the service. If external model extraction or answering is enabled, the relevant document text or passages are sent to the configured model provider.</li>
              <li>Human confirmation, review, and lock approval remain separate from model output. No model can approve the inventory through the evidence assistant.</li>
            </ol>
            <p className="mt-4 text-sm">Hosting location, retention/deletion, provider processing terms, and organizational privacy responsibilities depend on the deployment. They have not been established as a commercial commitment here.</p>
          </section>

          <section aria-labelledby="pilot-decisions">
            <h2 id="pilot-decisions" className="font-sans font-bold text-2xl text-registry">Before using real business data</h2>
            <ul className="mt-4 list-disc space-y-2 pl-6">
              <li>Confirm the accountable team, contact, hosting, retention/deletion process, access setup, and model-processing terms.</li>
              <li>Evaluate consented, representative documents and queries. Agree accuracy, abstention, review-effort, and traceability acceptance checks.</li>
              <li>Validate factor provenance, methodology, database operations, backups, and the presentation or pilot environment.</li>
            </ul>
            <p className="mt-5 text-sm">
              Read the <Link href="/company/privacy" className="text-emerald underline">prototype data-use notice</Link> and <Link href="/company/terms" className="text-emerald underline">service-status notes</Link>. For calculation background, consult the{' '}
              <a href="https://ghgprotocol.org/calculation-tools-faq" target="_blank" rel="noreferrer" className="text-emerald underline">GHG Protocol calculation guidance</a>; a reference link does not certify this product.
            </p>
          </section>
        </div>
      </div>
    </div>
  );
}
