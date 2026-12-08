'use client';

import React, { useState } from 'react';
import {
  formatEmissions,
  isValidNumeric,
  SCOPE_SERIES_SPEC,
} from '../../lib/climateFormat';
import { DataProvenanceBadge } from './DataProvenanceBadge';

/**
 * ScopeBreakdownBar — Accessible stacked emissions composition chart.
 * Never coerces missing scopes to 0; explicitly lists unrecorded scopes.
 */
export function ScopeBreakdownBar({
  title = 'Emissions by GHG Protocol Scope',
  scopes = [],
  unit = 'tCO2e',
  provenance,
}) {
  const validScopes = scopes.filter((s) => isValidNumeric(s.value) && Number(s.value) > 0);
  const missingScopes = scopes.filter((s) => !isValidNumeric(s.value));
  const total = validScopes.reduce((acc, s) => acc + Number(s.value), 0);

  return (
    <figure className="rounded-2xl border border-border-subtle bg-bg-surface p-5 space-y-4">
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <figcaption className="text-sm font-bold text-fg-primary">{title}</figcaption>
          <p className="text-xs text-fg-muted mt-0.5">
            Total recorded: <span className="font-mono tabular-nums font-semibold text-fg-primary">{formatEmissions(total > 0 ? total : null, { unit }).text}</span>
          </p>
        </div>
        {provenance && <DataProvenanceBadge provenance={provenance} compact />}
      </div>

      {/* Stacked bar */}
      <div
        className="w-full h-4 rounded-full bg-bg-muted overflow-hidden flex border border-border-subtle"
        role="img"
        aria-label={`${title}: ${validScopes
          .map((s) => `${(SCOPE_SERIES_SPEC[s.id]?.label || s.label)} ${formatEmissions(s.value, { unit }).text}`)
          .join(', ') || 'No scope data recorded'}`}
      >
        {total > 0 ? (
          validScopes.map((s) => {
            const spec = SCOPE_SERIES_SPEC[s.id] || SCOPE_SERIES_SPEC.scope1;
            const pct = (Number(s.value) / total) * 100;
            return (
              <div
                key={s.id}
                style={{ width: `${pct}%`, backgroundColor: spec.cssVar }}
                className="h-full border-r border-bg-surface last:border-r-0 transition-all duration-300"
                title={`${spec.label}: ${formatEmissions(s.value, { unit }).text} (${pct.toFixed(1)}%)`}
              />
            );
          })
        ) : (
          <div className="w-full h-full bg-bg-muted" />
        )}
      </div>

      {/* Accessible Legend + Tabular Values */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {scopes.map((s) => {
          const spec = SCOPE_SERIES_SPEC[s.id] || SCOPE_SERIES_SPEC.scope1;
          const fmt = formatEmissions(s.value, { unit });
          const pct = !fmt.missing && total > 0 ? `${((Number(s.value) / total) * 100).toFixed(1)}%` : '—';
          return (
            <div key={s.id} className="rounded-lg border border-border-subtle bg-bg-muted/60 px-3 py-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-fg-primary">
                <span
                  aria-hidden="true"
                  className="w-2.5 h-2.5 rounded-xs shrink-0"
                  style={{ backgroundColor: spec.cssVar }}
                />
                <span className="truncate">{s.label || spec.label}</span>
              </div>
              <div className="mt-1 flex items-baseline justify-between gap-2 font-mono tabular-nums text-xs">
                <span className={fmt.missing ? 'text-fg-muted' : 'text-fg-primary font-bold'}>
                  {fmt.missing ? 'Not recorded' : fmt.text}
                </span>
                <span className="text-fg-muted">{pct}</span>
              </div>
            </div>
          );
        })}
      </div>

      {missingScopes.length > 0 && (
        <p className="text-[11px] font-mono text-fg-muted">
          Missing observations ({missingScopes.map((m) => m.label || SCOPE_SERIES_SPEC[m.id]?.shortLabel).join(', ')}) are displayed as &ldquo;Not recorded&rdquo; and never coerced to zero.
        </p>
      )}
    </figure>
  );
}

/**
 * EmissionsTrendChart — Responsive accessible time-series chart with optional ±uncertainty
 * envelope and explicit missing-observation breaks (never connects across gaps as zero).
 */
export function EmissionsTrendChart({
  title = 'Emissions Trajectory',
  points = [],
  unit = 'tCO2e',
  provenance,
}) {
  const [activeIdx, setActiveIdx] = useState(null);
  const width = 560;
  const height = 200;
  const pad = { top: 20, right: 20, bottom: 32, left: 48 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const numericValues = points
    .filter((p) => isValidNumeric(p.value))
    .flatMap((p) => {
      const v = Number(p.value);
      const u = isValidNumeric(p.uncertaintyPct) ? (v * Math.abs(Number(p.uncertaintyPct))) / 100 : 0;
      return [v + u, Math.max(0, v - u)];
    });
  const maxVal = numericValues.length ? Math.max(...numericValues) * 1.12 : 100;
  const xStep = points.length > 1 ? plotW / (points.length - 1) : 0;

  const toX = (idx) => pad.left + idx * xStep;
  const toY = (v) => pad.top + plotH - (Number(v) / maxVal) * plotH;

  // Build disconnected SVG segments so missing observations create visible gaps
  const segments = [];
  let current = [];
  points.forEach((p, idx) => {
    if (isValidNumeric(p.value)) {
      current.push({ x: toX(idx), y: toY(p.value), idx, point: p });
    } else if (current.length) {
      segments.push(current);
      current = [];
    }
  });
  if (current.length) segments.push(current);

  const activePoint = activeIdx !== null ? points[activeIdx] : null;

  return (
    <figure className="rounded-2xl border border-border-subtle bg-bg-surface p-5 space-y-3">
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <figcaption className="text-sm font-bold text-fg-primary">{title}</figcaption>
          <p className="text-xs text-fg-muted mt-0.5">
            {activePoint
              ? `${activePoint.label}: ${formatEmissions(activePoint.value, { unit }).text}${
                  isValidNumeric(activePoint.uncertaintyPct) ? ` (±${activePoint.uncertaintyPct}%)` : ''
                }`
              : 'Focus or hover any observation point to inspect value and uncertainty.'}
          </p>
        </div>
        {provenance && <DataProvenanceBadge provenance={provenance} compact />}
      </div>

      <div className="w-full overflow-x-auto touch-pan-x">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="w-full min-w-[320px] h-auto"
          role="img"
          aria-label={`${title} across ${points.length} periods`}
        >
          {/* Horizontal reference gridlines */}
          {[0, 0.25, 0.5, 0.75, 1].map((t) => {
            const y = pad.top + plotH * (1 - t);
            const val = (maxVal * t).toFixed(0);
            return (
              <g key={t}>
                <line
                  x1={pad.left}
                  y1={y}
                  x2={width - pad.right}
                  y2={y}
                  stroke="var(--color-border-subtle)"
                  strokeDasharray="3 3"
                />
                <text
                  x={pad.left - 8}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="10"
                  fill="var(--color-fg-muted)"
                  fontFamily="var(--font-data)"
                >
                  {val}
                </text>
              </g>
            );
          })}

          {/* Uncertainty whiskers */}
          {points.map((p, idx) => {
            if (!isValidNumeric(p.value) || !isValidNumeric(p.uncertaintyPct)) return null;
            const v = Number(p.value);
            const delta = (v * Math.abs(Number(p.uncertaintyPct))) / 100;
            const x = toX(idx);
            return (
              <line
                key={`err-${p.label}`}
                x1={x}
                y1={toY(v + delta)}
                x2={x}
                y2={toY(Math.max(0, v - delta))}
                stroke="var(--color-secondary-accent)"
                strokeWidth="2"
                strokeOpacity="0.65"
              />
            );
          })}

          {/* Series line segments (broken on missing observations) */}
          {segments.map((seg, sIdx) => (
            <polyline
              key={`seg-${sIdx}`}
              fill="none"
              stroke="var(--color-accent-default)"
              strokeWidth="2.2"
              strokeLinejoin="round"
              strokeLinecap="round"
              points={seg.map((pt) => `${pt.x},${pt.y}`).join(' ')}
            />
          ))}

          {/* Interactive nodes + X labels */}
          {points.map((p, idx) => {
            const x = toX(idx);
            const valid = isValidNumeric(p.value);
            return (
              <g key={p.label}>
                <text
                  x={x}
                  y={height - 10}
                  textAnchor="middle"
                  fontSize="10"
                  fill="var(--color-fg-muted)"
                  fontFamily="var(--font-data)"
                >
                  {p.label}
                </text>
                {valid ? (
                  <circle
                    cx={x}
                    cy={toY(p.value)}
                    r={activeIdx === idx ? 5.5 : 4}
                    fill="var(--color-bg-surface)"
                    stroke="var(--color-accent-default)"
                    strokeWidth="2.2"
                    tabIndex={0}
                    role="button"
                    aria-label={`${p.label}: ${formatEmissions(p.value, { unit }).text}`}
                    onMouseEnter={() => setActiveIdx(idx)}
                    onFocus={() => setActiveIdx(idx)}
                    onMouseLeave={() => setActiveIdx(null)}
                    onBlur={() => setActiveIdx(null)}
                    className="cursor-pointer focus:outline-none"
                  />
                ) : (
                  <text
                    x={x}
                    y={pad.top + plotH - 6}
                    textAnchor="middle"
                    fontSize="10"
                    fill="var(--color-fg-muted)"
                    fontFamily="var(--font-data)"
                  >
                    —
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>

      {/* Screen-reader tabular fallback */}
      <table className="sr-only">
        <caption>{title}</caption>
        <thead>
          <tr>
            <th>Period</th>
            <th>Emissions ({unit})</th>
          </tr>
        </thead>
        <tbody>
          {points.map((p) => (
            <tr key={p.label}>
              <td>{p.label}</td>
              <td>{formatEmissions(p.value, { unit }).text}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
