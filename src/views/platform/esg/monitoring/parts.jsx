'use client';

// Small parts of the monitoring pages: states, and the curve of one meter.
import { memo, useEffect, useMemo, useRef, useState } from 'react';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { ChartFrame } from '../../../../components/ui/charts/ChartFrame';
import { axis } from '../../../../components/ui/charts/timeScale';
import { esgGet } from '../../../../lib/esgApi';
import { errorText } from '../ui';
import { TONE, dayMarks, figure, gaps, openCount, percent, rateUnit, stepAt, steps, worst } from './monitoringModel';
import { METERS, useMonitoringTexts } from './texts';

export const HATCH = { backgroundImage: 'repeating-linear-gradient(135deg, currentColor 0 1px, transparent 1px 5px)' };

export function Chip({ group, value, ...rest }) {
  const { code } = useMonitoringTexts();
  return <StatusChip tone={TONE[group][value]} data-state={value} className="!whitespace-normal" {...rest}>{code(group, value)}</StatusChip>;
}

/** Stands beside everything that comes from the invented factory. A dashed frame, so it is also seen in print. */
export function Simulated({ className = '' }) {
  const { M } = useMonitoringTexts();
  return <span data-simulated className={`inline-flex w-fit shrink-0 items-center rounded border border-dashed border-status-warning px-1.5 py-px text-caption font-semibold text-fg-primary ${className}`}>{M('simulated')}</span>;
}

export function OpenIncidents({ incidents }) {
  const { M } = useMonitoringTexts();
  const count = openCount(incidents);
  return count ? <StatusChip tone={TONE.severity[worst(incidents)]}>{M('openIncidents', { count })}</StatusChip> : null;
}

/** Ask again whenever the page has asked the service again (`now` is the time of its last answer). */
export function useAgain({ reload }, now) {
  const seen = useRef(now);
  useEffect(() => { if (seen.current !== now) { seen.current = now; reload(); } }, [now, reload]);
}

/** The same period for every request of a page. */
export const reportPath = (id, range, step) => `${METERS}/points/${id}/report?${new URLSearchParams({ start: range.start, end: range.end, step })}`;

/** The reports of several meters for the same days: { id: { data } or { error } }, filled as the answers arrive.
 * `stamp`: the newest reading; when it changes, the service is asked again and the old answer stays until then. */
export function useReports(ids, range, step, stamp) {
  const key = ids.map((id) => reportPath(id, range, step)).join(' ');
  const [state, setState] = useState({ key: '', reports: {} });
  useEffect(() => {
    let wanted = true;
    const put = (path, answer) => { if (wanted) setState((s) => ({ key, reports: { ...(s.key === key ? s.reports : {}), [path.split('/').at(-2)]: answer } })); };
    key.split(' ').filter(Boolean).forEach((path) => esgGet(path).then((data) => put(path, { data }), (e) => put(path, { error: errorText(e) })));
    return () => { wanted = false; };
  }, [key, stamp]);
  return state.key === key ? state.reports : {};
}

/** One sentence for one step: the time, the mean rate, and how much of the step was measured. */
export function useSay(report) {
  const { M, when, code } = useMonitoringTexts();
  const zone = report?.time_zone;
  return (r) => {
    if (!r) return '';
    const time = report.step === 'day' ? when(r.start, zone, 'day') : `${when(r.start, zone)}–${when(r.end, zone, 'time')}`;
    if (r.value === null) return M('chart.sayGap', { time, why: code('why', r.reason || 'GAP') });
    return `${M('chart.say', { time, value: figure(r.value), unit: rateUnit(report.nature, report.unit) })}${r.share < 1 ? `. ${M('chart.partly', { share: percent(r.share) })}` : ''}`;
  };
}

/** Everything that does not move with the pointer, so that moving it does not draw the curve again. */
const Drawing = memo(function Drawing({ rows, scale, bands, days }) {
  const [from, to] = [rows[0].from, rows.at(-1).to];
  const x = (t) => ((t - from) / (to - from)) * 100;
  const y = (v) => 100 - ((v - scale.min) / (scale.max - scale.min)) * 100;
  let path = '';
  rows.forEach((r, i) => { if (r.value !== null) path += `${i && rows[i - 1].value !== null ? 'L' : 'M'}${x(r.from).toFixed(3)} ${y(r.value).toFixed(2)}H${x(r.to).toFixed(3)}`; });
  return (
    <div aria-hidden="true" className="absolute inset-0">
      {scale.ticks.map((v) => <span key={v} className={`absolute inset-x-0 border-t ${v === 0 ? 'border-border-strong' : 'border-border-subtle'}`} style={{ top: `${y(v)}%` }} />)}
      {days.map((d) => <span key={d.iso} className="absolute inset-y-0 border-l border-border-subtle" style={{ left: `${d.left}%` }} />)}
      {gaps(rows).map((g) => <span key={g.from} data-gap className="absolute inset-y-0 min-w-px text-border-strong" style={{ ...HATCH, left: `${x(g.from)}%`, width: `${x(g.to) - x(g.from)}%` }} />)}
      {bands.map((b, i) => <span key={i} data-band={b.code} className={`absolute bottom-0 h-1.5 min-w-1 ${b.tone === 'danger' ? 'bg-status-danger' : 'bg-status-warning'}`} style={{ left: `${Math.max(0, x(b.from))}%`, width: `${Math.min(100, x(b.to)) - Math.max(0, x(b.from))}%` }} />)}
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 h-full w-full overflow-visible text-accent">
        <path data-curve d={path} fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      </svg>
    </div>
  );
});

/** Findings and flags of a report as bands under its curve. A gap is hatched already and gets none. */
export const bandsOf = (report) => [...(report?.findings || []).filter((f) => !['MISSING', 'NOT_CALIBRATED', 'LATE'].includes(f.code)).map((f) => ({ code: f.code, from: Date.parse(f.start), to: Date.parse(f.end), tone: f.state === 'SUSPECT' ? 'warning' : 'danger' })),
  ...(report?.flags || []).map((f) => ({ code: f.rule, from: Date.parse(f.start), to: Date.parse(f.end), tone: 'warning' }))];

/**
 * The curve of one meter. `time` and `onTime` are shared, so several curves show the same instant.
 * `small` is a strip without an axis; onSelect(step) opens a step (Enter or a click).
 */
export function Curve({ report, time, onTime, onSelect, small = false, label, title, period, source, children }) {
  const { M, when } = useMonitoringTexts();
  const say = useSay(report);
  const rows = useMemo(() => steps(report), [report]);
  const bands = useMemo(() => bandsOf(report), [report]);
  const days = useMemo(() => (rows.length && report.step !== 'day' ? dayMarks(rows[0].from, rows.at(-1).to, report.time_zone) : []), [rows, report]);
  const scale = axis([0, ...rows.map((r) => r.value).filter((v) => v !== null)]);
  if (!rows.length || !scale) return <p className="text-ui text-fg-secondary">{M('chart.nothing')}</p>;
  const [from, to] = [rows[0].from, rows.at(-1).to];
  const i = stepAt(rows, time);
  const chosen = rows[i];
  const left = chosen ? (((chosen.from + chosen.to) / 2 - from) / (to - from)) * 100 : 0;
  const y = (v) => 100 - ((v - scale.min) / (scale.max - scale.min)) * 100;
  const middle = (r) => (r.from + r.to) / 2;
  const find = (e) => { const box = e.currentTarget.getBoundingClientRect(); return from + ((e.clientX - box.left) / box.width) * (to - from); };
  const pointer = { onPointerMove: (e) => onTime(find(e)), onPointerDown: (e) => onTime(find(e)), onPointerLeave: () => onTime(null), onClick: onSelect && ((e) => { const r = rows[stepAt(rows, find(e))]; if (r) onSelect(r); }) };
  const inside = (
    <>
      <Drawing rows={rows} scale={scale} bands={bands} days={days} />
      {chosen && (
        <div aria-hidden="true" className="pointer-events-none">
          <span className="absolute inset-y-0 border-l border-fg-muted" style={{ left: `${left}%` }} />
          {chosen.value !== null && <span className="absolute h-2 w-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent ring-2 ring-bg-canvas" style={{ left: `${left}%`, top: `${y(chosen.value)}%` }} />}
          {!small && <p data-reading className={`absolute top-2 z-[1] w-max max-w-[15rem] rounded-control border border-border-strong bg-bg-surface px-2.5 py-1.5 text-caption text-fg-primary shadow-elevated ${left > 50 ? '-translate-x-full -ml-2' : 'ml-2'}`} style={{ left: `${left}%` }}>{say(chosen)}</p>}
        </div>)}
    </>
  );
  // The strip is a picture: the slider under the strips and the button beside it serve the keyboard.
  if (small) return <div data-strip className="relative h-14 touch-pan-y" {...pointer} onClick={undefined}>{inside}</div>;
  const key = (e) => {
    const now = i < 0 ? 0 : i;
    if (e.key === 'Enter' && onSelect) { e.preventDefault(); onSelect(rows[now]); return; }
    const next = { ArrowLeft: now - 1, ArrowDown: now - 1, ArrowRight: now + 1, ArrowUp: now + 1, PageUp: now - 24, PageDown: now + 24, Home: 0, End: rows.length - 1 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    onTime(middle(rows[Math.max(0, Math.min(rows.length - 1, next))]));
  };
  const said = rows[Math.max(0, i)];
  return (
    <ChartFrame title={title} unit={rateUnit(report.nature, report.unit)} period={period} source={source} data-curve-chart
      legend={<CurveLegend rows={rows} bands={bands} />}>
      <div className="flex gap-2">
        <div aria-hidden="true" className="relative h-56 w-11 shrink-0 text-right text-caption tabular-nums text-fg-muted sm:h-72 sm:w-14">
          {scale.ticks.map((v) => <span key={v} className="absolute right-0 -translate-y-1/2" style={{ top: `${y(v)}%` }}>{figure(v)}</span>)}
        </div>
        <div className="min-w-0 flex-1">
          <div role="slider" tabIndex={0} aria-label={label} aria-valuemin={1} aria-valuemax={rows.length} aria-valuenow={Math.max(0, i) + 1} aria-valuetext={say(said)}
            onKeyDown={key} onFocus={() => { if (i < 0) onTime(middle(rows[0])); }} onBlur={() => onTime(null)} {...pointer} className={`relative h-56 touch-pan-y sm:h-72 ${onSelect ? 'cursor-pointer' : ''}`}>{inside}</div>
          <Dates rows={rows} zone={report.time_zone} when={when} />
        </div>
      </div>
      {children}
    </ChartFrame>
  );
}

function CurveLegend({ rows, bands }) {
  const { M } = useMonitoringTexts();
  const mark = 'inline-block h-2.5 w-6 shrink-0';
  return (
    <ul className="flex flex-wrap gap-x-5 gap-y-1 text-caption text-fg-secondary">
      <li className="inline-flex items-center gap-2"><span aria-hidden="true" className="inline-block w-6 border-t-2 border-accent" />{M('chart.mean')}</li>
      {rows.some((r) => r.value === null) && <li className="inline-flex items-center gap-2"><span aria-hidden="true" className={`${mark} text-border-strong`} style={HATCH} />{M('chart.gap')}</li>}
      {bands.some((b) => b.tone === 'danger') && <li className="inline-flex items-center gap-2"><span aria-hidden="true" className="inline-block h-1.5 w-6 bg-status-danger" />{M('chart.notUsed')}</li>}
      {bands.some((b) => b.tone === 'warning') && <li className="inline-flex items-center gap-2"><span aria-hidden="true" className="inline-block h-1.5 w-6 bg-status-warning" />{M('chart.look')}</li>}
    </ul>
  );
}

/** A few dates under a curve, at round places of the local day. */
export function Dates({ rows, zone, when }) {
  const [from, to] = [rows[0].from, rows.at(-1).to];
  const hours = (to - from) / 3_600_000;
  const every = Math.max(1, Math.round(hours / 24 / 6));
  const starts = hours <= 50 ? rows.filter((r) => ['00:00', '06:00', '12:00', '18:00'].includes(when(r.start, zone, 'time'))) : rows.filter((r) => when(r.start, zone, 'time') === '00:00').filter((_, i) => i % every === 0);
  return (
    <div aria-hidden="true" className="relative mt-1.5 h-5 text-caption tabular-nums text-fg-muted">
      {starts.filter((r) => (r.from - from) / (to - from) < 0.93).map((r, i) => <span key={r.id} className={`absolute whitespace-nowrap ${i % 2 || (r.from - from) / (to - from) > 0.84 ? 'max-sm:hidden' : ''}`} style={{ left: `${((r.from - from) / (to - from)) * 100}%` }}>{when(r.start, zone, hours <= 50 ? 'time' : 'short')}</span>)}
    </div>
  );
}
