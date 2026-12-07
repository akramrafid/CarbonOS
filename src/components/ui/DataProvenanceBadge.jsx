import React from 'react';
import { AlertTriangle, CheckCircle2, Compass, FlaskConical } from 'lucide-react';
import { Badge } from './Badge';

export const PROVENANCE_CONFIG = {
  LIVE: {
    variant: 'emerald',
    dot: true,
    defaultLabel: 'LIVE',
    bannerLabel: 'LIVE TELEMETRY — PENDING VVB VERIFICATION',
    Icon: CheckCircle2,
    bannerClass:
      'bg-emerald/10 border-emerald/25 text-fg-primary dark:bg-emerald/15 dark:border-emerald/30'
  },
  SIMULATED: {
    variant: 'warning',
    dot: true,
    defaultLabel: 'SIMULATED',
    bannerLabel: 'ILLUSTRATIVE DATA — SIMULATED (NOT FIELD-MEASURED)',
    Icon: AlertTriangle,
    bannerClass:
      'bg-amber-500/10 border-amber-500/30 text-fg-primary dark:bg-amber-950/30 dark:border-amber-700/50'
  },
  MOCK: {
    variant: 'info',
    dot: false,
    defaultLabel: 'MOCK',
    bannerLabel: 'PROTOTYPE / MOCK WORKFLOW — NOT PRODUCTION DATA',
    Icon: FlaskConical,
    bannerClass:
      'bg-blue-500/10 border-blue-500/30 text-fg-primary dark:bg-blue-950/30 dark:border-blue-800/50'
  },
  ROADMAP: {
    variant: 'neutral',
    dot: false,
    defaultLabel: 'ROADMAP',
    bannerLabel: 'ROADMAP PREVIEW — ARCHITECTURE TARGET (NOT YET ISSUED)',
    Icon: Compass,
    bannerClass:
      'bg-bg-elevated border-border-subtle text-fg-primary'
  }
};

export function DataProvenanceBadge({
  status = 'SIMULATED',
  label = null,
  size = 'sm',
  className = ''
}) {
  const key = String(status || 'SIMULATED').toUpperCase();
  const cfg = PROVENANCE_CONFIG[key] || PROVENANCE_CONFIG.SIMULATED;
  return (
    <Badge
      variant={cfg.variant}
      size={size}
      dot={cfg.dot}
      className={className}
      data-provenance-status={key}
    >
      {label || cfg.defaultLabel}
    </Badge>
  );
}

export function IllustrativeDataWatermark({
  status = 'SIMULATED',
  title = null,
  description = null,
  sourceNote = null,
  className = ''
}) {
  const key = String(status || 'SIMULATED').toUpperCase();
  const cfg = PROVENANCE_CONFIG[key] || PROVENANCE_CONFIG.SIMULATED;
  const Icon = cfg.Icon;

  return (
    <div
      role="note"
      aria-label={title || cfg.bannerLabel}
      data-provenance-watermark={key}
      className={`rounded-2xl border p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${cfg.bannerClass} ${className}`.trim()}
    >
      <div className="flex items-start gap-3 min-w-0">
        <Icon className="w-5 h-5 shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" aria-hidden="true" />
        <div className="space-y-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <DataProvenanceBadge status={key} />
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
          Not Verified Credits
        </span>
      </div>
    </div>
  );
}

export default DataProvenanceBadge;
