'use client';

import React from 'react';
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Clock,
  Cpu,
  FileCheck2,
  Lock,
  Radio,
  ShieldAlert,
  ShieldCheck,
  WifiOff,
} from '@/components/ui/icons';
import {
  formatEmissions,
  formatUncertaintyRange,
  formatIsoDate,
  SCOPE_SERIES_SPEC,
} from '../../lib/climateFormat';
import { DataProvenanceBadge } from './DataProvenanceBadge';

/**
 * ScopeIndicator — Communicates GHG Protocol scope via text + geometric marker + semantic token.
 */
export function ScopeIndicator({ scope = 'scope1', compact = false }) {
  const spec = SCOPE_SERIES_SPEC[scope] || SCOPE_SERIES_SPEC.scope1;
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-border-strong bg-bg-elevated px-2 py-0.5 font-mono text-[11px] font-semibold text-fg-primary">
      <span
        aria-hidden="true"
        className="w-2 h-2 rounded-xs shrink-0"
        style={{ backgroundColor: spec.cssVar }}
      />
      <span>{compact ? spec.shortLabel : spec.label}</span>
    </span>
  );
}

/**
 * UncertaintyIndicator — Displays IPCC 95% CI or explicit unquantified state. Never fabricates precision.
 */
export function UncertaintyIndicator({ value, uncertaintyPct, unit = 'tCO2e' }) {
  const formatted = formatUncertaintyRange(value, uncertaintyPct, { unit });
  return (
    <span
      className="inline-flex items-center gap-1.5 font-mono text-[11px] tabular-nums text-fg-secondary"
      title={formatted.text}
    >
      <span className="uppercase tracking-wider text-[10px] text-fg-muted">95% CI:</span>
      <span>{formatted.quantified ? formatted.pctText : 'Not quantified'}</span>
    </span>
  );
}

const EVIDENCE_STATES = {
  LOCKED: { icon: Lock, label: 'Locked Snapshot', cls: 'border-accent/40 bg-accent/10 text-fg-primary' },
  APPROVED: { icon: FileCheck2, label: 'Dual-Control Approved', cls: 'border-accent/40 bg-accent/10 text-fg-primary' },
  SUBMITTED: { icon: Clock, label: 'Pending Review', cls: 'border-border-strong bg-bg-elevated text-fg-primary' },
  DRAFT: { icon: Clock, label: 'Draft', cls: 'border-border-subtle bg-bg-muted text-fg-secondary' },
  MISSING: { icon: AlertTriangle, label: 'Evidence Missing', cls: 'border-rose-600/40 dark:border-rose-400/40 bg-rose-500/10 text-fg-primary' },
  DEMO: { icon: AlertTriangle, label: 'Demo Fixture', cls: 'border-amber-600/40 dark:border-amber-400/40 bg-amber-500/10 text-fg-primary' },
};

export function EvidenceStatus({ status = 'DRAFT' }) {
  const cfg = EVIDENCE_STATES[status] || EVIDENCE_STATES.DRAFT;
  const Icon = cfg.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-semibold ${cfg.cls}`}>
      <Icon className="w-3 h-3 shrink-0" aria-hidden="true" />
      <span>{cfg.label}</span>
    </span>
  );
}

const MODEL_READINESS = {
  VERIFIED_CALIBRATED: { label: 'Field-Calibrated Model', tone: 'border-accent/40 bg-accent/10 text-fg-primary' },
  PROVISIONAL: { label: 'Provisional — Review Required', tone: 'border-border-strong bg-bg-elevated text-fg-primary' },
  SYNTHETIC_NON_ASSURANCE: { label: 'Synthetic Baseline — Non-Assurance', tone: 'border-amber-600/40 dark:border-amber-400/40 bg-amber-500/10 text-fg-primary' },
  GATED_INSUFFICIENT_DATA: { label: 'Gated — Insufficient Ground Data', tone: 'border-rose-600/40 dark:border-rose-400/40 bg-rose-500/10 text-fg-primary' },
};

export function ModelReadinessBadge({ readiness = 'SYNTHETIC_NON_ASSURANCE' }) {
  const cfg = MODEL_READINESS[readiness] || MODEL_READINESS.SYNTHETIC_NON_ASSURANCE;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-semibold ${cfg.tone}`}>
      <Cpu className="w-3 h-3 shrink-0" aria-hidden="true" />
      <span>{cfg.label}</span>
    </span>
  );
}

/**
 * AssuranceBoundary — Enforces explicit assurance boundary disclosure.
 * Externally assured state requires an explicit verifier evidence reference.
 */
export function AssuranceBoundary({ assured = false, verifierRef = null, note }) {
  const isAssured = Boolean(assured && verifierRef);
  return (
    <div
      className={`rounded-xl border px-3.5 py-2.5 flex items-start gap-2.5 text-xs ${
        isAssured
          ? 'border-accent/40 bg-accent/10 text-fg-primary'
          : 'border-border-strong bg-bg-muted text-fg-secondary'
      }`}
    >
      {isAssured ? (
        <ShieldCheck className="w-4 h-4 text-accent shrink-0 mt-0.5" aria-hidden="true" />
      ) : (
        <ShieldAlert className="w-4 h-4 text-fg-secondary shrink-0 mt-0.5" aria-hidden="true" />
      )}
      <div className="space-y-0.5">
        <div className="font-mono text-[11px] font-semibold uppercase tracking-wider text-fg-primary">
          {isAssured ? `Externally Assured (${verifierRef})` : 'Not Externally Assured or Verified'}
        </div>
        <p className="text-xs text-fg-secondary leading-relaxed">
          {note ||
            (isAssured
              ? 'Assurance statement linked to locked snapshot digest.'
              : 'Internal deterministic accounting output; independent third-party VVB assurance is not implied.')}
        </p>
      </div>
    </div>
  );
}

const CONNECTIVITY_MAP = {
  CONNECTED: { icon: Radio, label: 'API Connected', cls: 'border-accent/40 bg-accent/10 text-fg-primary' },
  DEGRADED: { icon: AlertTriangle, label: 'Degraded Link', cls: 'border-amber-600/40 dark:border-amber-400/40 bg-amber-500/10 text-fg-primary' },
  OFFLINE: { icon: WifiOff, label: 'Offline / Unreachable', cls: 'border-rose-600/40 dark:border-rose-400/40 bg-rose-500/10 text-fg-primary' },
  DEMO_ISOLATED: { icon: CheckCircle2, label: 'Isolated Demo Session', cls: 'border-amber-600/40 dark:border-amber-400/40 bg-amber-500/10 text-fg-primary' },
};

export function ConnectivityStatus({ status, state, label }) {
  const raw = String(status || state || 'OFFLINE').toUpperCase();
  const normalized =
    raw === 'DEMO' || raw === 'SANDBOX' || raw === 'PREVIEW' ? 'DEMO_ISOLATED' : raw;
  const cfg = CONNECTIVITY_MAP[normalized] || CONNECTIVITY_MAP.OFFLINE;
  const Icon = cfg.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-semibold ${cfg.cls}`}>
      <Icon className="w-3 h-3 shrink-0" aria-hidden="true" />
      <span>{label || cfg.label}</span>
    </span>
  );
}

export function FreshnessIndicator({ observedAt, label = 'Observed' }) {
  const formatted = formatIsoDate(observedAt);
  const missing = formatted === '—';
  return (
    <span className="inline-flex items-center gap-1.5 font-mono text-[11px] tabular-nums text-fg-muted">
      <Clock className="w-3 h-3 shrink-0" aria-hidden="true" />
      <span>{missing ? 'Timestamp unavailable' : `${label}: ${formatted}`}</span>
    </span>
  );
}

export function MethodologyReference({ standard, version, sha256 }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-border-subtle bg-bg-muted px-2.5 py-1 font-mono text-[11px] text-fg-secondary">
      <BookOpen className="w-3 h-3 text-secondary-accent shrink-0" aria-hidden="true" />
      <span className="font-semibold text-fg-primary">{standard}</span>
      {version && <span className="text-fg-muted">({version})</span>}
      {sha256 && <span className="text-fg-muted">sha256:{String(sha256).slice(0, 8)}</span>}
    </span>
  );
}

/**
 * EmissionsMetric — Enterprise climate KPI card combining tabular precision,
 * explicit missing-data handling, uncertainty, scope tag, and 5D provenance.
 */
export function EmissionsMetric({
  label,
  value,
  unit = 'tCO2e',
  scope,
  uncertaintyPct,
  provenance,
  observedAt,
  methodology,
}) {
  const formatted = formatEmissions(value, { unit });
  return (
    <div className="rounded-2xl border border-border-subtle bg-bg-surface p-5 space-y-3 shadow-sm">
      <div className="flex items-start justify-between gap-2 flex-wrap">
        <span className="text-xs font-semibold uppercase tracking-wider text-fg-muted">{label}</span>
        {scope && <ScopeIndicator scope={scope} compact />}
      </div>
      <div className="flex items-baseline gap-2 flex-wrap" data-metric="true">
        <span
          className={`font-mono tabular-nums text-2xl sm:text-3xl font-bold tracking-tight ${
            formatted.missing ? 'text-fg-muted' : 'text-fg-primary'
          }`}
          aria-label={formatted.accessibleLabel}
        >
          {formatted.missing ? '—' : formatted.valueText}
        </span>
        {!formatted.missing && (
          <span className="font-mono text-xs font-semibold text-fg-secondary">{formatted.unit}</span>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-border-subtle">
        <UncertaintyIndicator value={value} uncertaintyPct={uncertaintyPct} unit={unit} />
        {observedAt && <FreshnessIndicator observedAt={observedAt} />}
      </div>
      {(provenance || methodology) && (
        <div className="flex flex-wrap items-center gap-2">
          {provenance && <DataProvenanceBadge provenance={provenance} compact />}
          {methodology && <MethodologyReference standard={methodology} />}
        </div>
      )}
    </div>
  );
}
