'use client';

// One value for each column, above or below zero. Columns can have different widths when the width is a quantity too (a cost
// curve). The direction and the outline carry the meaning, so nothing depends on colour. Values are the service's own.
// The arrow keys and the pointer read single columns; the same figures are in the table that belongs to the chart.
import { useState } from 'react';
import { ChartFrame } from './ChartFrame';
import { axis } from './timeScale';

/**
 * columns: [{ id, size?, value, strong?, mark? }]; size is the width in any unit, mark a short text below the column
 * line?: values of a second line in the same unit, one for each column
 * describe(column, index): one sentence; onSelect(column): Enter or a click on a column
 */
export function ColumnChart({ title, unit, period, source, columns, line, legend, summary, format, describe, onSelect, children, ...rest }) {
  const [at, setAt] = useState(null);
  const scale = axis([0, ...columns.map((c) => c.value), ...(line || [])]);
  const whole = columns.reduce((sum, c) => sum + (c.size ?? 1), 0);
  if (!columns.length || !scale || !whole) return null;
  const y = (v) => 100 - ((v - scale.min) / (scale.max - scale.min)) * 100;
  const placed = columns.reduce((done, c) => {
    const left = done.length ? done.at(-1).left + done.at(-1).width : 0;
    return [...done, { ...c, left, width: ((c.size ?? 1) / whole) * 100 }];
  }, []);
  const find = (e) => {
    const box = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - box.left) / box.width) * 100;
    return Math.max(0, placed.findLastIndex((c) => c.left <= x));
  };
  const key = (e) => {
    const from = at ?? 0;
    if (e.key === 'Enter' && onSelect) { e.preventDefault(); onSelect(columns[from]); return; }
    const next = { ArrowLeft: from - 1, ArrowDown: from - 1, ArrowRight: from + 1, ArrowUp: from + 1, Home: 0, End: columns.length - 1 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    setAt(Math.max(0, Math.min(columns.length - 1, next)));
  };
  const chosen = at ?? 0;
  const middle = (c) => c.left + c.width / 2;
  return (
    <ChartFrame title={title} unit={unit} period={period} legend={legend} source={source} data-column-chart {...rest}>
      <div className="flex gap-2">
        <div aria-hidden="true" className="relative h-56 w-12 shrink-0 text-right text-caption tabular-nums text-fg-muted sm:h-72 sm:w-16">
          {scale.ticks.map((v) => <span key={v} className="absolute right-0 -translate-y-1/2" style={{ top: `${y(v)}%` }}>{format(v)}</span>)}
        </div>
        <div className="min-w-0 flex-1">
          <div role="slider" tabIndex={0} aria-label={`${title}. ${summary}`} aria-valuemin={1} aria-valuemax={columns.length} aria-valuenow={chosen + 1} aria-valuetext={describe(columns[chosen], chosen)}
            onKeyDown={key} onFocus={() => setAt(chosen)} onBlur={() => setAt(null)} onPointerMove={(e) => setAt(find(e))} onPointerLeave={() => setAt(null)}
            onClick={(e) => onSelect?.(columns[find(e)])} className={`relative h-56 touch-pan-y sm:h-72 ${onSelect ? 'cursor-pointer' : ''}`}>
            <div aria-hidden="true">
              {scale.ticks.map((v) => <span key={v} className={`absolute inset-x-0 border-t ${v === 0 ? 'border-fg-muted' : 'border-border-subtle'}`} style={{ top: `${y(v)}%` }} />)}
              {placed.map((c, i) => (
                <span key={c.id} data-column={c.id} data-strong={c.strong ? '' : undefined} className="absolute px-px" style={{ left: `${c.left}%`, width: `${c.width}%`, top: `${y(Math.max(0, c.value))}%`, height: `max(2px, ${Math.abs(y(c.value) - y(0))}%)` }}>
                  <span className={`block h-full min-w-px ${c.value < 0 ? 'rounded-b' : 'rounded-t'} ${c.strong ? 'bg-accent' : 'border border-fg-muted bg-fg-muted/20'} ${at === i ? 'ring-2 ring-fg-primary' : ''}`} />
                </span>))}
              {line && (
                <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 h-full w-full overflow-visible text-fg-secondary">
                  {/* The wider line underneath has the colour of the page, so the line is also seen in front of a column. */}
                  {['text-bg-canvas', 'text-fg-secondary'].map((color, k) => <path key={color} className={color} d={line.map((v, i) => `${i ? 'L' : 'M'}${middle(placed[i])} ${y(v)}`).join('')} fill="none" stroke="currentColor" strokeWidth={k ? 2 : 6} strokeLinejoin="round" vectorEffect="non-scaling-stroke" />)}
                </svg>)}
              {at !== null && (
                <p data-reading className={`pointer-events-none absolute top-2 z-[1] w-max max-w-[15rem] rounded-control border border-border-strong bg-bg-surface px-2.5 py-1.5 text-caption text-fg-primary shadow-elevated ${middle(placed[at]) > 50 ? '-translate-x-full -ml-2' : 'ml-2'}`} style={{ left: `${middle(placed[at])}%` }}>{describe(columns[at], at)}</p>)}
            </div>
          </div>
          {columns.some((c) => c.mark) && (
            <div aria-hidden="true" className="relative mt-1.5 h-5 text-caption tabular-nums text-fg-muted">
              {placed.map((c, i) => (c.mark && (columns.length < 9 || i % 2 === 0) ? <span key={c.id} className="absolute -translate-x-1/2 whitespace-nowrap" style={{ left: `${middle(c)}%` }}>{c.mark}</span> : null))}
            </div>)}
        </div>
      </div>
      {children}
    </ChartFrame>
  );
}
