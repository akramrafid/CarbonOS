'use client';

// One quantity month by month: what was recorded (solid line), what is estimated (dashed line in its range), and an
// optional reference (dotted). A month without a record interrupts the line. The values are the service's own.
// The arrow keys and the pointer read single months; the same figures are in the table that belongs to the chart.
import { useState } from 'react';
import { ChartFrame } from './ChartFrame';
import { axis, pieces } from './timeScale';

const LINE = { 0: 'text-accent', 1: 'text-scope-1', 2: 'text-scope-2', 3: 'text-scope-3' };
const Mark = ({ children }) => <svg viewBox="0 0 24 10" aria-hidden="true" className="h-2.5 w-6 shrink-0">{children}</svg>;
const stroke = { fill: 'none', stroke: 'currentColor', strokeWidth: 2 };

/**
 * rows: [{ month, value?, estimate?, low?, high?, baseline?, expected?, goal?, flagged?, missing? }], one per month (or per
 *   year); a line without low and high has no range, `goal` is a single mark
 * words: { recorded, estimate, range, baseline, missing, expected, goal, flagged, today, axis }
 * monthText(month, short), format(value, exact), describe(row): one sentence for a month
 */
export function TimeChart({ title, unit, period, source, rows, scope = 2, words, summary, monthText, format, describe, children, ...rest }) {
  const [at, setAt] = useState(null);
  const n = rows.length;
  const scale = axis(rows.flatMap((r) => [r.value, r.estimate, r.low, r.high, r.baseline, r.expected, r.goal]));
  if (!scale) return null;
  const x = (i) => ((i + 0.5) / n) * 100;
  const y = (v) => 100 - ((v - scale.min) / (scale.max - scale.min)) * 100;
  const path = (points) => points.map(([i, v], k) => `${k ? 'L' : 'M'}${x(i)} ${y(v)}`).join('');
  const lastKnown = rows.findLastIndex((r) => Number.isFinite(r.value));
  const firstAhead = rows.findIndex((r) => Number.isFinite(r.estimate));
  const ahead = firstAhead < 0 ? [] : rows.map((r, i) => [i, r]).slice(firstAhead);
  const start = firstAhead > 0 && lastKnown === firstAhead - 1 ? [[lastKnown, rows[lastKnown].value]] : [];
  const band = !ahead.some(([, r]) => Number.isFinite(r.low)) ? [] : [...start.map(([i, v]) => [i, v, v]), ...ahead.map(([i, r]) => [i, r.low, r.high])];
  const flagged = rows.findIndex((r) => r.flagged);
  const has = (key) => rows.some((r) => Number.isFinite(r[key]));
  const missing = rows.some((r) => r.missing);
  const yearly = rows.every((r) => r.month.slice(5, 7) === '01');
  const color = LINE[scope] || LINE[2];

  const move = (e) => {
    const box = e.currentTarget.getBoundingClientRect();
    setAt(Math.max(0, Math.min(n - 1, Math.floor(((e.clientX - box.left) / box.width) * n))));
  };
  const key = (e) => {
    const from = at ?? Math.max(0, lastKnown);
    const next = { ArrowLeft: from - 1, ArrowDown: from - 1, ArrowRight: from + 1, ArrowUp: from + 1, Home: 0, End: n - 1 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    setAt(Math.max(0, Math.min(n - 1, next)));
  };
  const chosen = at ?? Math.max(0, flagged >= 0 ? flagged : lastKnown);

  const legend = (
    <ul className={`flex flex-wrap gap-x-5 gap-y-1 text-caption text-fg-secondary ${color}`}>
      {[
        has('value') && ['recorded', <Mark key="m"><path d="M1 5H23" {...stroke} /></Mark>],
        has('estimate') && ['estimate', <Mark key="m"><path d="M1 5H23" {...stroke} strokeDasharray="5 3" /></Mark>],
        has('estimate') && has('low') && ['range', <Mark key="m"><rect x="1" width="22" height="10" fill="currentColor" opacity="0.25" /></Mark>],
        has('baseline') && ['baseline', <Mark key="m"><path d="M1 5H23" {...stroke} className="text-fg-muted" strokeDasharray="1.5 3" /></Mark>],
        flagged >= 0 && has('high') && ['expected', <Mark key="m"><rect x="9" width="6" height="10" fill="currentColor" className="text-fg-muted" opacity="0.4" /></Mark>],
        has('goal') && ['goal', <Mark key="m"><path d="M12 1l4 4-4 4-4-4z" {...stroke} className="text-fg-primary" /></Mark>],
        missing && ['missing', <Mark key="m"><path d="M9 2l6 6M15 2l-6 6" {...stroke} className="text-status-warning" /></Mark>],
      ].filter(Boolean).map(([id, mark]) => <li key={id} className="inline-flex items-center gap-2">{mark}<span className="text-fg-secondary">{words[id]}</span></li>)}
    </ul>
  );

  return (
    <ChartFrame title={title} unit={unit} period={period} legend={legend} data-time-chart
      source={[scale.min > 0 && words.axis?.(format(scale.min)), source].filter(Boolean).join(' ')} {...rest}>
      <div className="flex gap-2">
        <div aria-hidden="true" className="relative h-56 w-11 shrink-0 text-right text-caption tabular-nums text-fg-muted sm:h-72 sm:w-14">
          {scale.ticks.map((v) => <span key={v} className="absolute right-0 -translate-y-1/2" style={{ top: `${y(v)}%` }}>{format(v)}</span>)}
        </div>
        <div className="min-w-0 flex-1">
          {/* A slider over the months: the only role whose arrow keys and spoken value fit "read one month after another". */}
          <div role="slider" tabIndex={0} aria-label={`${title}. ${summary}`} aria-valuemin={1} aria-valuemax={n} aria-valuenow={chosen + 1} aria-valuetext={describe(rows[chosen])}
            onKeyDown={key} onFocus={() => setAt(chosen)} onBlur={() => setAt(null)} onPointerMove={move} onPointerDown={move} onPointerLeave={() => setAt(null)}
            className={`relative h-56 touch-pan-y sm:h-72 ${color}`}>
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-0 h-full w-full overflow-visible">
              {scale.ticks.map((v) => <path key={v} d={`M0 ${y(v)}H100`} className="text-border-subtle" fill="none" stroke="currentColor" strokeWidth="1" vectorEffect="non-scaling-stroke" />)}
              {firstAhead > 0 && <path d={`M${(firstAhead / n) * 100} 0V100`} className="text-border-strong" fill="none" stroke="currentColor" strokeWidth="1" vectorEffect="non-scaling-stroke" />}
              {band.length > 0 && <path data-band d={`${path(band.map(([i, low]) => [i, low]))}${path([...band].reverse().map(([i, , high]) => [i, high])).replace('M', 'L')}Z`} fill="currentColor" opacity="0.22" />}
              {pieces(rows, 'baseline').map((p) => <path key={`b${p[0][0]}`} d={path(p)} {...stroke} className="text-fg-muted" strokeDasharray="2 4" vectorEffect="non-scaling-stroke" />)}
              {pieces(rows, 'value').map((p) => <path key={`v${p[0][0]}`} data-recorded d={path(p)} {...stroke} strokeLinejoin="round" vectorEffect="non-scaling-stroke" />)}
              {ahead.length > 0 && <path data-estimate d={path([...start, ...ahead.map(([i, r]) => [i, r.estimate])])} {...stroke} strokeDasharray="7 4" vectorEffect="non-scaling-stroke" />}
              {at !== null && <path d={`M${x(at)} 0V100`} className="text-fg-muted" fill="none" stroke="currentColor" strokeWidth="1" vectorEffect="non-scaling-stroke" />}
            </svg>
            {/* Points and signs are not part of the stretched drawing, so they keep their shape. */}
            <div aria-hidden="true">
              {rows.map((r, i) => (r.flagged && Number.isFinite(r.low) && Number.isFinite(r.high)
                ? <span key={`e${r.month}`} data-expected className="absolute w-3 -translate-x-1/2 rounded-sm bg-fg-muted opacity-40" style={{ left: `${x(i)}%`, top: `${y(r.high)}%`, height: `${y(r.low) - y(r.high)}%` }} /> : null))}
              {[...pieces(rows, 'value').filter((p) => p.length === 1).map(([[i, v]]) => [i, v]), ...ahead.map(([i, r]) => [i, r.estimate]), ...(flagged >= 0 && Number.isFinite(rows[flagged].value) ? [[flagged, rows[flagged].value]] : [])].map(([i, v]) => (
                <span key={`p${i}`} className="absolute h-1.5 w-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-current ring-1 ring-bg-canvas sm:h-2 sm:w-2 sm:ring-2" style={{ left: `${x(i)}%`, top: `${y(v)}%` }} />))}
              {rows.map((r, i) => (Number.isFinite(r.goal) ? <svg key={`g${r.month}`} data-goal viewBox="0 0 12 12" className="absolute h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 text-fg-primary" style={{ left: `${x(i)}%`, top: `${y(r.goal)}%` }}><path d="M6 1l5 5-5 5-5-5z" {...stroke} /></svg> : null))}
              {rows.map((r, i) => (r.missing ? <svg key={`m${r.month}`} data-missing viewBox="0 0 8 8" className="absolute bottom-1 h-2.5 w-2.5 -translate-x-1/2 text-status-warning" style={{ left: `${x(i)}%` }}><path d="M1 1l6 6M7 1L1 7" {...stroke} /></svg> : null))}
              {firstAhead > 0 && <span className="absolute top-0 -translate-x-full whitespace-nowrap pr-1.5 text-caption text-fg-muted" style={{ left: `${(firstAhead / n) * 100}%` }}>{words.today}</span>}
              {at !== null && (
                <p data-reading className={`pointer-events-none absolute top-6 z-[1] w-max max-w-[15rem] rounded-control border border-border-strong bg-bg-surface px-2.5 py-1.5 text-caption text-fg-primary shadow-elevated ${x(at) > 50 ? '-translate-x-full -ml-2' : 'ml-2'}`} style={{ left: `${x(at)}%` }}>{describe(rows[at])}</p>)}
            </div>
          </div>
          <div aria-hidden="true" className="relative mt-1.5 h-5 text-caption text-fg-muted">
            {rows.map((r, i) => {
              const m = r.month.slice(5, 7);
              if (m !== '01' && m !== '07') return null;
              if (yearly && n > 9 && i % 2) return null;
              return <span key={r.month} className={`absolute -translate-x-1/2 whitespace-nowrap ${m === '07' && n > 24 ? 'max-sm:hidden' : ''}`} style={{ left: `clamp(1.75rem, ${x(i)}%, calc(100% - 1.75rem))` }}>{monthText(r.month)}</span>;
            })}
          </div>
        </div>
      </div>
      {children}
    </ChartFrame>
  );
}
