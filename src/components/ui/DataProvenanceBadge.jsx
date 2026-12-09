import React from 'react';
import { AlertTriangle, CheckCircle2, Compass, FlaskConical } from '@/components/ui/icons';
import { Badge } from './Badge';
import { resolveProvenanceDisplay } from '../../lib/provenance';

export const PROVENANCE_CONFIG = {
  LIVE: {
    variant: 'emerald',
    dot: true,
    defaultLabel: 'LIVE · UNVERIFIED',
    bannerLabel: 'LIVE OBSERVED TELEMETRY — PENDING EXTERNAL VERIFICATION',
    Icon: CheckCircle2,
    bannerClass:
      'bg-emerald/10 border-emerald/25 text-fg-primary dark:bg-emerald/15 dark:border-emerald/30',
    assuranceBadge: 'Pending Verification',
  },
  SIMULATED: {
    variant: 'warning',
    dot: false,
    defaultLabel: 'SYNTHETIC',
    bannerLabel: 'ILLUSTRATIVE DATA — SYNTHETIC (NOT FIELD-MEASURED)',
    Icon: AlertTriangle,
    bannerClass:
      'bg-amber-500/10 border-amber-500/30 text-fg-primary dark:bg-amber-950/30 dark:border-amber-700/50',
    assuranceBadge: 'Not Verified Credits',
  },
  MOCK: {
    variant: 'info',
    dot: false,
    defaultLabel: 'DEMO SAMPLE',
    bannerLabel: 'DEMO FIXTURE — SAMPLE DATA (NOT PRODUCTION OR AUDITED)',
    Icon: FlaskConical,
    bannerClass:
      'bg-blue-500/10 border-blue-500/30 text-fg-primary dark:bg-blue-950/30 dark:border-blue-800/50',
    assuranceBadge: 'Demo Only — Not Audited',
  },
  ROADMAP: {
    variant: 'neutral',
    dot: false,
    defaultLabel: 'ROADMAP',
    bannerLabel: 'ROADMAP PREVIEW — ARCHITECTURE TARGET (NOT YET ISSUED)',
    Icon: Compass,
    bannerClass:
      'bg-bg-elevated border-border-subtle text-fg-primary',
    assuranceBadge: 'Not Issued',
  },
};

function resolveVisualMeta({ contract, status }) {
  if (contract) {
    const resolved = resolveProvenanceDisplay(contract);
    const visualMap = {
      LIVE_OBSERVED: PROVENANCE_CONFIG.LIVE,
      DEMO_FIXTURE: PROVENANCE_CONFIG.MOCK,
      SYNTHETIC: PROVENANCE_CONFIG.SIMULATED,
      STALE_CACHED: PROVENANCE_CONFIG.SIMULATED,
      MODELED: PROVENANCE_CONFIG.ROADMAP,
      UNAVAILABLE: PROVENANCE_CONFIG.ROADMAP,
    };
    const base = visualMap[resolved.code] || PROVENANCE_CONFIG.SIMULATED;
    return {
      key: resolved.code,
      variant: resolved.variant,
      dot: resolved.dot,
      defaultLabel: resolved.label,
      bannerLabel: resolved.bannerLabel,
      assuranceBadge: resolved.assuranceBadge,
      Icon: base.Icon,
      bannerClass: base.bannerClass,
    };
  }
  const key = String(status || 'SIMULATED').toUpperCase();
  const cfg = PROVENANCE_CONFIG[key] || PROVENANCE_CONFIG.SIMULATED;
  return { key, ...cfg };
}

export function DataProvenanceBadge({
  contract = null,
  status = 'SIMULATED',
  label = null,
  size = 'sm',
  className = '',
}) {
  const cfg = resolveVisualMeta({ contract, status });
  return (
    <Badge
      variant={cfg.variant}
      size={size}
      dot={cfg.dot}
      className={className}
      data-provenance-status={cfg.key}
      data-provenance-origin={contract?.origin || undefined}
      data-provenance-verification={contract?.verification || undefined}
    >
      {label || cfg.defaultLabel}
    </Badge>
  );
}

export function IllustrativeDataWatermark({
  contract = null,
  status = 'SIMULATED',
  title = null,
  description = null,
  sourceNote = null,
  className = '',
}) {
  const cfg = resolveVisualMeta({ contract, status });
  const Icon = cfg.Icon;

  return (
    <div
      role="note"
      aria-label={title || cfg.bannerLabel}
      data-provenance-watermark={cfg.key}
      className={`rounded-2xl border p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${cfg.bannerClass} ${className}`.trim()}
    >
      <div className="flex items-start gap-3 min-w-0">
        <Icon className="w-5 h-5 shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" aria-hidden="true" />
        <div className="space-y-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <DataProvenanceBadge contract={contract} status={status} />
            <span className="font-mono text-xs font-bold tracking-tight text-fg-primary">
              {title || cfg.bannerLabel}
            </span>
          </div>
          {description && (
            <p className="text-xs text-fg-secondary leading-relaxed">
              {description}
            </p>
          )}
          {sourceNote && (
            <p className="text-[11px] font-mono text-fg-muted">
              Source basis: {sourceNote}
            </p>
          )}
        </div>
      </div>
      <div className="shrink-0">
        <span className="inline-block font-mono text-[10px] font-bold uppercase tracking-widest px-2.5 py-1 rounded-lg border border-border-subtle bg-bg-surface text-fg-secondary">
          {cfg.assuranceBadge}
        </span>
      </div>
    </div>
  );
}

export default DataProvenanceBadge;
