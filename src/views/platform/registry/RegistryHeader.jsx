import React from 'react';
import { Landmark, RefreshCw, Download, ShieldCheck, Fingerprint } from '@/components/ui/icons';
import PageHeader from '@/components/ui/PageHeader';
import Button from '@/components/ui/Button';
import Badge from '@/components/ui/Badge';
import { DataProvenanceBadge, IllustrativeDataWatermark } from '@/components/ui/DataProvenanceBadge';
import { DEMO_PROVENANCE_CONTRACT } from '@/lib/provenance';
import { StatCard } from '@/components/ui/StatCard';

export function RegistryHeader({
  isLiveConnected,
  isLoading,
  fetchRegistryData,
  handleDownloadBtrCsv
}) {
  return (
    <div className="mb-8">
        <div className="flex flex-wrap items-center gap-2 sm:gap-3 mb-3">
          <DataProvenanceBadge
            contract={DEMO_PROVENANCE_CONTRACT}
            label="UNOFFICIAL REGISTRY BRIDGE SANDBOX"
          />
          <span className="text-fg-muted text-xs">•</span>
          <span className="font-mono text-[11px] text-fg-secondary">Independent Software Prototype</span>
          <span className="text-fg-muted text-xs">•</span>
          <span className="font-mono text-[11px] text-fg-muted">Not Affiliated with Government of Bangladesh, DoE, UNDP, or World Bank</span>
        </div>

        <IllustrativeDataWatermark
          contract={DEMO_PROVENANCE_CONTRACT}
          title="REGISTRY SANDBOX PROTOTYPE — ILLUSTRATIVE DATA ONLY"
          description="Demonstrates Article 6.2 / JCM data structures and BTR export formatting using sample figures. No official sovereign registry connection, Letter of Authorization, or issued ITMO credits exist in this deployment."
          sourceNote="Local sandbox fixtures (no external government registry integration active)"
          className="mb-6"
        />

        <PageHeader
          title="Carbon Registry Bridge (Sandbox)"
          description="Independent software prototype modeling carbon registry reconciliation, Article 6.2 corresponding adjustment schemas, and BTR CSV export templates."
          badge={<Badge variant="neutral">Prototype Schema</Badge>}
          breadcrumbs={[
            { label: 'Platform', path: '/platform/mrv-dashboard' },
            { label: 'Carbon Registry', path: '/platform/carbon-registry' }
          ]}
          secondaryActions={
            <div className="flex flex-wrap items-center gap-2">
                <div className="flex items-center space-x-2 px-3 py-1.5 rounded-xl bg-bg-surface border border-border-subtle">
                  <div
                    className={`w-2.5 h-2.5 rounded-full ${isLiveConnected
                        ? 'bg-emerald-500'
                    : 'bg-amber-500'
                }`}
              ></div>
                  <span className="font-mono text-xs font-bold text-fg-primary">
                    {isLiveConnected ? 'CONNECTED: Local Bridge API (Sandbox)' : 'SANDBOX: Illustrative Local Fixtures'}
                  </span>
              </div>

              <Button
                variant="secondary"
                size="sm"
                onClick={fetchRegistryData}
                disabled={isLoading}
              >
                <RefreshCw size={13} className={`mr-1.5 ${isLoading ? 'animate-spin' : ''}`} />
                <span>{isLoading ? 'Syncing...' : 'Sync Sandbox'}</span>
              </Button>

              <Button
                variant="primary"
                size="sm"
                onClick={handleDownloadBtrCsv}
              >
                <Download size={13} className="mr-1.5" />
                <span>Sample BTR CSV</span>
              </Button>
            </div>
          }
        />

        {/* Quick Metrics Strip (Illustrative Sandbox) */}
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4 pt-2">
          <StatCard
            title="Sample Serialized Volume"
            value="10,000.0"
            unit="tCO2e"
            trend="neutral"
            subtitle="Illustrative sandbox fixture (not issued)"
          />
          <StatCard
            title="Modeled ITMO Split"
            value="5,000.0"
            unit="tCO2e"
            trend="neutral"
            subtitle="Example 50% bilateral template"
          />
          <StatCard
            title="Modeled Host Retention"
            value="5,000.0"
            unit="tCO2e"
            trend="neutral"
            subtitle="Example 50% retention template"
          />
          <StatCard
            title="Rule-Engine Screening"
            value="Sample Pass"
            trend="neutral"
            subtitle="Illustrative policy-check template"
            icon={<ShieldCheck size={16} className="text-accent" />}
          />
          <StatCard
            title="Hash-Chain Integrity"
            value="Local SHA-256"
            trend="neutral"
            subtitle="Tamper-evident hash chain (not external audit)"
            icon={<Fingerprint size={16} className="text-accent" />}
            className="col-span-2 sm:col-span-1"
          />
        </div>
      </div>
      );
}

      export default RegistryHeader;
