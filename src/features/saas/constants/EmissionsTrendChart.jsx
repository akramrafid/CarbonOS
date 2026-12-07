import React, { useState } from 'react';

// Catmull-Rom Bezier Spline Helper for Smooth Curves
export function getSplinePath(points) {
  if (!points || points.length === 0) return '';
  let d = `M ${points[0].x} ${points[0].y}`;
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i === 0 ? i : i - 1];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2 < points.length ? i + 2 : i + 1];

    const cp1x = p1.x + (p2.x - p0.x) / 6;
    const cp1y = p1.y + (p2.y - p0.y) / 6;
    const cp2x = p2.x - (p3.x - p1.x) / 6;
    const cp2y = p2.y - (p3.y - p1.y) / 6;

    d += ` C ${cp1x.toFixed(1)} ${cp1y.toFixed(1)}, ${cp2x.toFixed(1)} ${cp2y.toFixed(1)}, ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`;
  }
  return d;
}

// Wide Emissions Trend Chart (Smooth Spline Area Chart)
export const EmissionsTrendChart = ({ isLight = false, total = 2450 }) => {
  const [hoveredPoint, setHoveredPoint] = useState(null);

  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const seasonalWeights = [0.88, 0.82, 0.94, 1.06, 1.18, 1.25, 1.16, 1.10, 1.02, 0.94, 0.86, 0.82];
  const safeTotal = Math.max(12, parseFloat(total) || 2450);
  const avgMonthly = safeTotal / 12;

  const rawValues = seasonalWeights.map(w => Math.round(avgMonthly * w));
  const maxVal = Math.max(...rawValues, 10) * 1.15;
  const minVal = Math.max(0, Math.min(...rawValues) * 0.7);
  const range = maxVal - minVal || 1;

  const actualPoints = months.map((month, idx) => {
    const x = 45 + idx * 49;
    const val = rawValues[idx];
    const y = 140 - ((val - minVal) / range) * 105;
    return { x, y: Math.max(28, Math.min(140, y)), val, month };
  });

  const targetPoints = months.map((_, idx) => {
    const x = 45 + idx * 49;
    const targetVal = avgMonthly * (1.10 - 0.025 * idx);
    const y = 140 - ((targetVal - minVal) / range) * 105;
    return { x, y: Math.max(28, Math.min(140, y)) };
  });

  const actualCurve = getSplinePath(actualPoints);
  const targetCurve = getSplinePath(targetPoints);
  const areaPath = `${actualCurve} L 585 140 L 45 140 Z`;

  const gridTicks = [
    { label: Math.round(maxVal).toString(), y: 35 },
    { label: Math.round(minVal + range * 0.66).toString(), y: 70 },
    { label: Math.round(minVal + range * 0.33).toString(), y: 105 },
    { label: Math.round(minVal).toString(), y: 140 }
  ];

  return (
    <div className="relative w-full h-full flex flex-col justify-between">
      {hoveredPoint && (
        <div
          className={`absolute top-1 -translate-x-1/2 z-20 px-2.5 py-1 rounded-lg border text-[10px] font-mono font-bold shadow-md pointer-events-none whitespace-nowrap ${isLight
            ? 'bg-bg-surface text-fg-primary border-border-subtle'
            : 'bg-bg-surface text-accent border-border-subtle'
            }`}
          style={{ left: `${Math.min(88, Math.max(12, (hoveredPoint.x / 620) * 100))}%` }}
        >
          {hoveredPoint.month}: {hoveredPoint.val.toLocaleString()} tCO₂e
        </div>
      )}

      <svg viewBox="0 0 620 170" className="w-full h-auto overflow-visible select-none" preserveAspectRatio="none">
        <defs>
          <linearGradient id="emissionsSplineArea" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="var(--color-accent-default)" stopOpacity={isLight ? 0.35 : 0.45} />
            <stop offset="50%" stopColor="var(--color-viz-emerald-bright)" stopOpacity={isLight ? 0.15 : 0.20} />
            <stop offset="100%" stopColor="var(--color-accent-default)" stopOpacity={0.0} />
          </linearGradient>
        </defs>

        {gridTicks.map((grid, idx) => (
          <g key={idx}>
            <text
              x="8"
              y={grid.y + 3}
              fill={isLight ? 'var(--color-viz-axis-light-muted)' : 'var(--color-viz-axis-dark-muted)'}
              fontSize="8"
              fontFamily="monospace"
            >
              {grid.label}
            </text>
            <line
              x1="35"
              y1={grid.y}
              x2="600"
              y2={grid.y}
              stroke={isLight ? 'var(--color-viz-grid-light)' : 'var(--color-viz-grid-dark)'}
              strokeDasharray="3 3"
              strokeWidth="1"
            />
          </g>
        ))}

        <path
          d={targetCurve}
          fill="none"
          stroke={isLight ? 'var(--color-viz-axis-dark-soft)' : 'var(--color-viz-target-dark)'}
          strokeWidth="1.5"
          strokeDasharray="4 4"
          strokeOpacity="0.7"
        />

        <path
          d={areaPath}
          fill="url(#emissionsSplineArea)"
        />

        <path
          d={actualCurve}
          fill="none"
          stroke="var(--color-accent-default)"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {actualPoints.map((pt, i) => (
          <g key={i}>
            <text
              x={pt.x}
              y="160"
              textAnchor="middle"
              fill={isLight ? 'var(--color-viz-axis-dark-muted)' : 'var(--color-viz-axis-dark-soft)'}
              fontSize="8.5"
              fontFamily="sans-serif"
              fontWeight={hoveredPoint?.month === pt.month ? 'bold' : 'normal'}
            >
              {pt.month}
            </text>
            <circle
              cx={pt.x}
              cy={pt.y}
              r={hoveredPoint?.month === pt.month ? 5 : 3}
              fill={hoveredPoint?.month === pt.month ? 'var(--color-viz-emerald-bright)' : 'var(--color-accent-default)'}
              stroke={isLight ? 'var(--color-bg-surface)' : 'var(--color-bg-canvas)'}
              strokeWidth="1.5"
              className="transition-all duration-150 cursor-pointer"
              onMouseEnter={() => setHoveredPoint(pt)}
              onMouseLeave={() => setHoveredPoint(null)}
            />
          </g>
        ))}
      </svg>
    </div >
  );
};
