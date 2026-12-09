import React from 'react';
import { AlertTriangle, CheckCircle, Loader2 } from '@/components/ui/icons';

export function AssetHealthAlertsCard({ trendsLoading, hasAlerts, allAlerts }) {
  return (
    <div className="bg-bg-surface border border-border-subtle p-6 sm:p-8 rounded-3xl shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-6">
        <div className="flex items-center">
          <span className="w-2.5 h-2.5 rounded-full bg-secondary-accent mr-3" aria-hidden="true" />
          <h2 className="font-sans font-bold text-2xl text-fg-primary">Carbon Asset Health Alerts</h2>
        </div>
        <span className="flex items-center text-[11px] font-mono bg-bg-muted text-secondary-accent px-2.5 py-1 rounded-md border border-border-subtle font-semibold">
          TIER B (PERENNIALS)
        </span>
      </div>

      <div className="space-y-3 max-h-[300px] overflow-y-auto pr-2 scrollbar-thin">
        {trendsLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-6 h-6 animate-spin text-secondary-accent" aria-hidden="true" />
          </div>
        ) : !hasAlerts ? (
          <div className="text-xs text-fg-secondary font-mono text-center py-12 border border-border-subtle rounded-xl bg-bg-muted">
            NO TIER B DIAGNOSIS DATA YET
          </div>
        ) : (
          allAlerts.map((t, i) => {
            if (t.isBlynk) {
              const isCritical = t.risk_percentage > 80;
              return (
                <div
                  key={`blynk-alert-${i}`}
                  className="p-4 border border-border-strong bg-bg-muted rounded-xl flex items-start transition-colors"
                >
                  <AlertTriangle
                    className={`w-5 h-5 mr-3 shrink-0 mt-0.5 ${
                      isCritical ? 'text-status-danger' : 'text-status-warning'
                    }`}
                    aria-hidden="true"
                  />
                  <div className="w-full">
                    <div className="flex justify-between items-center gap-2">
                      <div
                        className={`text-sm font-bold tracking-wide ${
                          isCritical ? 'text-status-danger' : 'text-status-warning'
                        }`}
                      >
                        {t.region.toUpperCase()}: {t.risk_type === 'offline' ? 'OFFLINE' : 'WARNING'}
                      </div>
                      <div className="text-xs font-mono tabular-nums text-fg-primary font-semibold">
                        {t.risk_percentage}% Threat
                      </div>
                    </div>
                    <div className="text-xs text-fg-secondary font-sans mt-1.5 leading-relaxed">
                      {t.message}
                    </div>
                    <div className="text-[11px] text-fg-muted font-mono mt-2">
                      Source: Server Telemetry Feed • Verification Status:{' '}
                      {t.risk_type === 'offline' ? 'FAILED' : 'FLAGGED'}
                    </div>
                  </div>
                </div>
              );
            }

            return (
              <div
                key={i}
                className="p-4 border border-border-subtle bg-bg-muted rounded-xl flex items-start transition-colors hover:border-border-strong"
              >
                {t.risk_percentage > 0 ? (
                  <AlertTriangle
                    className={`w-5 h-5 mr-3 shrink-0 mt-0.5 ${
                      t.risk_percentage > 20 ? 'text-status-danger' : 'text-status-warning'
                    }`}
                    aria-hidden="true"
                  />
                ) : (
                  <CheckCircle className="w-5 h-5 text-accent mr-3 shrink-0 mt-0.5" aria-hidden="true" />
                )}
                <div className="w-full">
                  <div className="flex justify-between items-center gap-2">
                    <div
                      className={`text-sm font-semibold tracking-wide ${
                        t.risk_percentage > 20
                          ? 'text-status-danger'
                          : t.risk_percentage > 0
                            ? 'text-status-warning'
                            : 'text-accent'
                      }`}
                    >
                      Region: {t.region.toUpperCase()}
                    </div>
                    <div className="text-xs font-mono tabular-nums text-fg-primary font-semibold">
                      {t.risk_percentage}% At Risk
                    </div>
                  </div>
                  <div className="text-[11px] text-fg-muted font-mono mt-1">
                    Total Tier B scans: {t.total_diagnoses} | At risk: {t.at_risk_count}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

export default AssetHealthAlertsCard;
