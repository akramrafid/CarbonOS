'use client';

import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  formatEmissions,
  isValidNumeric,
  SCOPE_SERIES_SPEC,
} from '../../lib/climateFormat';
import { DataProvenanceBadge } from './DataProvenanceBadge';

/**
 * Stacked composition of the recorded scopes. A scope without a value is listed as not recorded, never drawn as zero.
 * The exact values belong in the table beside it, so the legend carries only name and share.
 */
export function ScopeBreakdownBar({ title, scopes = [], unit = 'tCO₂e', pending = false }) {
  const { t } = useTranslation();
  const none = pending ? '—' : t('workspace.cc.notRecorded'); // not read yet is not the same as not recorded
  const valid = scopes.filter((s) => isValidNumeric(s.value) && Number(s.value) > 0);
  const total = valid.reduce((acc, s) => acc + Number(s.value), 0);
  const share = (s) => `${((Number(s.value) / total) * 100).toFixed(1)}%`;
  const color = (s) => SCOPE_SERIES_SPEC[s.id].cssVar;
  return (
    <figure className="space-y-3">
      <figcaption className="text-sm font-semibold text-fg-primary">{title}</figcaption>
      <div className="flex h-4 w-full gap-0.5 overflow-hidden rounded" role="img"
        aria-label={`${title}: ${valid.map((s) => `${s.label} ${formatEmissions(s.value, { unit }).text}`).join(', ') || none}`}>
        {valid.length === 0 && <div className="h-full w-full bg-bg-muted" />}
        {valid.map((s) => (
          <div key={s.id} data-scope={s.id} className="h-full" style={{ width: share(s), backgroundColor: color(s) }} title={`${s.label}: ${formatEmissions(s.value, { unit }).text} (${share(s)})`} />
        ))}
      </div>
      <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-fg-secondary">
        {scopes.map((s) => (
          <li key={s.id} className="flex items-center gap-2">
            <span aria-hidden="true" className="h-2.5 w-2.5 shrink-0 rounded-sm" style={{ backgroundColor: color(s) }} />
            <span>{s.label}</span>
            <span className="tabular-nums text-fg-primary">{isValidNumeric(s.value) && total > 0 ? share(s) : none}</span>
          </li>
        ))}
      </ul>
    </figure>
  );
}

/** A round axis step, so gridlines sit on numbers people read (2,000 and not 2,315). */
function niceStep(max, count = 4) {
  const raw = max / count;
  const power = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 2.5, 5, 10].map((m) => m * power).find((v) => v >= raw);
}

/**
 * EmissionsTrendChart — Responsive accessible time-series chart with optional ±uncertainty
 * envelope and explicit missing-observation breaks (never connects across gaps as zero).
 */
export function EmissionsTrendChart({
  title,
  points = [],
  unit = 'tCO₂e',
  provenance,
}) {
  const { t: tr } = useTranslation();
  const [activeIdx, setActiveIdx] = useState(null);
  const width = 560;
  const height = 200;
  const pad = { top: 20, right: 20, bottom: 32, left: 52 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const numericValues = points
    .filter((p) => isValidNumeric(p.value))
    .flatMap((p) => {
      const v = Number(p.value);
      const u = isValidNumeric(p.uncertaintyPct) ? (v * Math.abs(Number(p.uncertaintyPct))) / 100 : 0;
      return [v + u, Math.max(0, v - u)];
    });
  const step = niceStep(numericValues.length ? Math.max(...numericValues) : 100);
  const ticks = Array.from({ length: Math.ceil((numericValues.length ? Math.max(...numericValues) : 100) / step) + 1 }, (_, i) => i * step);
  const maxVal = ticks[ticks.length - 1];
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
    <figure className="space-y-3">
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <figcaption className="text-sm font-bold text-fg-primary">{title}</figcaption>
          <p className="text-xs text-fg-muted mt-0.5">
            {activePoint
              ? `${activePoint.label}: ${formatEmissions(activePoint.value, { unit }).text}${
                  isValidNumeric(activePoint.uncertaintyPct) ? ` (±${activePoint.uncertaintyPct}%)` : ''
                }`
              : tr('workspace.cc.trendHint')}
          </p>
        </div>
        {provenance && <DataProvenanceBadge contract={provenance} />}
      </div>

      <div className="w-full overflow-x-auto touch-pan-x">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="w-full min-w-[320px] h-auto"
          role="group"
          aria-label={`${title}: ${points.map((p) => `${p.label} ${formatEmissions(p.value, { unit }).text}`).join(', ')}`}
        >
          {/* Horizontal reference gridlines */}
          {ticks.map((tick) => {
            const y = toY(tick);
            const val = tick.toLocaleString('en-US');
            return (
              <g key={tick}>
                <line
                  x1={pad.left}
                  y1={y}
                  x2={width - pad.right}
                  y2={y}
                  stroke="var(--color-border-subtle)"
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
                  textAnchor={points.length === 1 ? 'middle' : idx === 0 ? 'start' : idx === points.length - 1 ? 'end' : 'middle'}
                  fontSize="11"
                  fill="var(--color-fg-secondary)"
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
            <th>{tr('workspace.common.period')}</th>
            <th>{unit}</th>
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
