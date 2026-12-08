import React from 'react';
import { DataProvenanceBadge } from '@/components/ui/DataProvenanceBadge';
import {
  CONNECTIVITY_STATES,
  DEMO_PROVENANCE_CONTRACT,
  PROVENANCE_ORIGINS,
  VERIFICATION_STATES,
  createProvenanceContract,
} from '@/lib/provenance';

export function SystemTelemetryCard({ deviceConnected, mitigatedToday }) {
  const provenance = deviceConnected
    ? createProvenanceContract({
        origin: PROVENANCE_ORIGINS.LIVE_OBSERVED,
        verification: VERIFICATION_STATES.DRAFT_UNVERIFIED,
        connectivity: CONNECTIVITY_STATES.CONNECTED,
        observedAt: new Date().toISOString(),
        lineage: { sourceSystem: 'local-iot-station' },
      })
    : DEMO_PROVENANCE_CONTRACT;

  return (
    <div className="bg-bg-surface border border-border-subtle p-6 sm:p-8 rounded-3xl shadow-sm">
      <div className="flex flex-wrap justify-between items-center gap-3 mb-6">
        <h2 className="font-sans font-bold text-2xl text-fg-primary flex items-center">
          System Telemetry
        </h2>
        <DataProvenanceBadge
          contract={provenance}
          label={deviceConnected ? 'CONNECTED · UNVERIFIED' : 'NO LIVE HARDWARE — DEMO MODE'}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="p-4 bg-bg-muted border border-border-subtle rounded-xl flex justify-between items-center">
          <div>
            <div className="font-mono text-[11px] text-fg-muted mb-2">CONNECTED SENSOR NODES</div>
            <div className="font-mono tabular-nums text-xl text-fg-primary font-bold">
              {deviceConnected ? '1 (Local Test Station)' : '0 Connected'}
            </div>
          </div>
          {deviceConnected && (
            <span className="text-[10px] font-mono text-accent bg-bg-surface border border-accent/30 px-2 py-0.5 rounded">
              LOCAL FEED
            </span>
          )}
        </div>

        <div className="p-4 bg-bg-muted border border-border-subtle rounded-xl">
          <div className="font-mono text-[11px] text-fg-muted mb-2">SATELLITE SCENE STATUS</div>
          <div className="font-mono text-xl text-fg-primary font-bold">
            {deviceConnected ? 'Pending Scene Sync' : 'No Live Pass Configured'}
          </div>
        </div>

        <div className="p-4 bg-bg-muted border border-border-subtle rounded-xl flex justify-between items-center">
          <div>
            <div className="font-mono text-[11px] text-fg-muted mb-2">MODELED DAILY MITIGATION</div>
            <div className="font-mono tabular-nums text-xl text-accent font-bold">
              {deviceConnected && Number.isFinite(mitigatedToday) ? `${mitigatedToday.toFixed(4)} tCO2e` : 'Unavailable (Offline)'}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default SystemTelemetryCard;
