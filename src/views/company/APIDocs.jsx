'use client';

import React from 'react';
import Link from 'next/link';
import { PageHeader } from '../../components/ui/PageHeader';
import { Badge } from '../../components/ui/Badge';

const IMPLEMENTED_ENDPOINTS = [
  ['GET', '/healthz', 'Public', 'Process liveness check for deployment health monitors.'],
  ['GET', '/readyz', 'Public', 'Real readiness probe verifying database connectivity and storage availability.'],
  ['POST', '/api/esg/demo/session', 'Public (when demo enabled)', 'Provisions an isolated, ephemeral demo tenant with segregated owner/reviewer personas.'],
  ['POST', '/api/esg/ingest', 'write', 'Ingests authorized tenant documents for evidence-linked retrieval.'],
  ['POST', '/api/esg/query', 'read', 'Queries indexed tenant or shared corpus passages with citations and insufficient-evidence guardrails.'],
  ['POST', '/api/esg/activities', 'write', 'Creates a draft GHG activity record linked to an authorized source document.'],
  ['POST', '/api/esg/periods/{period_id}/calculate', 'write', 'Runs deterministic Decimal-based Scope 1, 2, and 3 calculations for a reporting period.'],
  ['GET', '/api/esg/audit-trail', 'audit', 'Returns append-only tenant audit logs (restricted to auditor/admin roles).'],
];

const QUERY_EXAMPLE = `curl --request POST "$CARBONOS_API_URL/api/esg/query" \\
  --header "Authorization: Bearer $CARBONOS_ACCESS_TOKEN" \\
  --header "X-Organization-Id: $CARBONOS_ORGANIZATION_ID" \\
  --header "Content-Type: application/json" \\
  --data '{"query":"What does the uploaded policy say about boiler inspections?","corpus":"tenant_docs"}'`;

const APIDocs = () => {
  return (
    <div className="pt-12 pb-8 sm:pt-16 sm:pb-12 min-h-[80dvh] flex flex-col items-center noise-overlay">
      <div className="max-w-4xl w-full mx-auto px-6 lg:px-12">
        <PageHeader
          title="ESG Developer API Guide"
          description="Implemented authenticated endpoints for evidence retrieval, reviewed activity ledgers, and deterministic emissions calculation."
          badge={<Badge variant="neutral">API REFERENCE</Badge>}
          align="center"
        />

        <div className="bg-bg-canvas registry-border p-8 md:p-12 rounded-[2rem] shadow-[0_0_30px_rgba(0,200,83,0.05)] mt-12 space-y-8">
          <section>
            <h2 className="font-sans font-bold text-2xl text-registry mb-4">Authentication &amp; Tenant Isolation</h2>
            <p className="font-sans text-mist text-sm leading-relaxed">
              Protected ESG routes require a bearer JWT from the configured OIDC provider (or an explicit ephemeral demo token when enabled) and a valid organization membership checked server-side. This page documents implemented ESG routes only; it does not claim a public live IoT ingestion API or government registry endpoint.
            </p>
          </section>

          <section>
            <h2 className="font-sans font-bold text-xl text-registry mb-4">Implemented Endpoint Surface</h2>
            <ul className="divide-y divide-border-subtle rounded-xl border border-border-subtle bg-bg-surface px-5">
              {IMPLEMENTED_ENDPOINTS.map(([method, path, permission, desc]) => (
                <li key={path} className="py-4">
                  <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                    <span className="font-mono text-xs font-bold text-emerald">{method}</span>
                    <code className="text-sm text-registry">{path}</code>
                    <span className="font-mono text-[10px] text-mist">({permission})</span>
                  </div>
                  <p className="mt-1.5 text-xs text-mist">{desc}</p>
                </li>
              ))}
            </ul>
          </section>

          <section>
            <h2 className="font-sans font-bold text-xl text-registry mb-3">Authorized Evidence Query Example</h2>
            <pre className="bg-bg-surface border border-border-subtle p-5 rounded-xl font-mono text-xs text-mist overflow-x-auto whitespace-pre-wrap">
              <code>{QUERY_EXAMPLE}</code>
            </pre>
            <div className="mt-5">
              <Link
                href="/platform/esg"
                className="inline-flex items-center font-semibold text-sm text-emerald underline underline-offset-4"
              >
                Open the ESG Evidence Workspace →
              </Link>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
};

export default APIDocs;
