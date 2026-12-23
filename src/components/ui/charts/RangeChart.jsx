'use client';

// How far each figure may be from the true value. The interval is the service's own (95 %); the browser only places it
// on an axis. A figure whose uncertainty is not known gets a dashed line and the words, never a narrow band.
import { ChartFrame } from './ChartFrame';

const roundUp = (max) => {
  const power = 10 ** Math.floor(Math.log10(max || 1));
  return [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map((m) => m * power).find((v) => v >= max);
};

/** rows: [{ id, label, value, low, high, text, detail?, unknown, fill }] */
export function RangeChart({ title, unit, period, source, rows, format, ...rest }) {
  const top = roundUp(Math.max(...rows.flatMap((r) => [r.high ?? 0, r.value ?? 0]), 0));
  const at = (v) => `${(v / top) * 100}%`;
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => f * top);
  return (
    <ChartFrame title={title} unit={unit} period={period} source={source} {...rest}>
      <ul className="space-y-4">
        {rows.map((r) => (
          <li key={r.id} data-range={r.id} data-range-known={!r.unknown}>
            <p className="flex flex-wrap items-baseline justify-between gap-x-4 text-ui">
              <span className="text-fg-primary">{r.label}</span>
              <span className="tabular-nums text-fg-secondary">
                {r.value === null ? r.text : <><span className="font-semibold text-fg-primary">{format(r.value)}</span> {r.text}</>}
              </span>
            </p>
            {r.detail && <p className="text-caption text-fg-muted">{r.detail}</p>}
            {r.value !== null && (
              <div aria-hidden="true" className="relative mt-1.5 h-4 bg-[linear-gradient(to_right,var(--color-border-subtle)_1px,transparent_1px)] bg-[length:25%_100%]">
                {r.unknown
                  ? <span className="absolute inset-x-0 top-1/2 border-t-2 border-dashed border-border-strong" />
                  : <span className={`absolute top-1/2 h-2 -translate-y-1/2 rounded-sm opacity-35 ${r.fill}`} style={{ left: at(r.low), width: at(r.high - r.low) }} />}
                <span className={`absolute top-1/2 h-4 w-1 -translate-x-1/2 -translate-y-1/2 rounded-sm ring-2 ring-bg-canvas ${r.fill}`} style={{ left: at(r.value) }} />
              </div>
            )}
          </li>
        ))}
      </ul>
      <p aria-hidden="true" className="flex justify-between text-caption tabular-nums text-fg-muted">{ticks.map((v) => <span key={v}>{format(v).replace(/\.0+$/, '')}</span>)}</p>
    </ChartFrame>
  );
}
