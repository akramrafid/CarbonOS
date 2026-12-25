'use client';

// Small parts of the Earth Observatory: what kind of information something is, states, the legend, the line of dates and the chart.
import { useState } from 'react';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { axis } from '../../../../components/ui/charts/timeScale';
import { ChartFrame } from '../../../../components/ui/charts/ChartFrame';
import { Button, Table } from '../ui';
import { places } from './observatoryModel';
import { hectares, twoPlaces, useObservatoryTexts } from './texts';

// Each kind has its own shape, so that it can be told apart without colour and in print.
const line = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.6 };
const KIND = {
  OBSERVED: ['text-status-info', <circle key="k" cx="7" cy="7" r="4.5" fill="currentColor" />],
  CLASS: ['text-secondary-accent', <path key="k" d="M2 2h4v4H2zM8 2h4v4H8zM2 8h4v4H2zM8 8h4v4H8z" fill="currentColor" />],
  CHANGE: ['text-status-warning', <path key="k" d="M1.5 5h8L7 2.5M12.5 9h-8L7 11.5" {...line} />],
  FIELD: ['text-accent', <path key="k" d="M7 13S2.5 8.5 2.5 5.5a4.5 4.5 0 0 1 9 0C11.5 8.5 7 13 7 13z" fill="currentColor" />],
  MODEL: ['text-fg-muted', <path key="k" d="M7 1.5 12.5 7 7 12.5 1.5 7z" {...line} strokeDasharray="2 1.5" />],
  MISSING: ['text-fg-muted', <path key="k" d="M1 6 6 1M1 13 13 1M8 13l5-5" {...line} />],
  EXPERIMENTAL: ['text-status-warning', <path key="k" d="M5 1.5h4M6 1.5V6L2.5 12.5h9L8 6V1.5" {...line} />],
  VERIFIED: ['text-status-success', <path key="k" d="M7 1l5 2v4c0 3-2.2 5-5 6-2.8-1-5-3-5-6V3zM4.5 7l2 2 3-3.5" {...line} />],
};
export function KindChip({ kind }) {
  const { G } = useObservatoryTexts();
  const [color, shape] = KIND[kind];
  return <span data-kind={kind} className="inline-flex items-center gap-1.5 text-caption font-medium text-fg-primary"><svg viewBox="0 0 14 14" aria-hidden="true" className={`h-3.5 w-3.5 shrink-0 ${color}`}>{shape}</svg>{G(`kind.${kind}`)}</span>;
}
export function KindGuide() {
  const { G } = useObservatoryTexts();
  return <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2" data-kind-guide>{Object.keys(KIND).map((k) => <div key={k}><dt><KindChip kind={k} /></dt><dd className="mt-0.5 text-ui text-fg-secondary">{G(`kindNote.${k}`)}</dd></div>)}</dl>;
}

// Only an outside body's document earns the tick. Everything inside the organization stays "information".
const TONE = { QUALITY_PASSED: 'info', QUALITY_FAILED: 'danger', REVIEW_REQUESTED: 'waiting', REVIEWED: 'info', ACCEPTED_INTERNALLY: 'info', EXTERNALLY_VERIFIED: 'success', REJECTED: 'danger', INFERENCE_GENERATED: 'waiting',
  MET: 'info', MISSING: 'danger', OUTSIDE: 'neutral', INSUFFICIENT_EVIDENCE: 'waiting', NOT_ESTIMABLE: 'neutral', NOT_ELIGIBLE: 'danger', READY_FOR_SPECIALIST: 'info', CALCULATED: 'info', BLOCKED: 'danger', ACTIVE: 'info', PROPOSED: 'waiting', INACTIVE: 'danger' };
export function StateChip({ value, group = 'state' }) {
  const { code } = useObservatoryTexts();
  return <StatusChip tone={TONE[value]} data-state={value} className="!whitespace-normal">{code(group, value)}</StatusChip>;
}

const HATCH = { backgroundImage: 'repeating-linear-gradient(135deg, currentColor 0 1.5px, transparent 1.5px 5px)' };
/** The colour of a class as the service painted it. Without a colour the pixels are hatched or not painted. */
export function Swatch({ colour, hatched }) {
  return <span aria-hidden="true" className="inline-block h-3.5 w-3.5 shrink-0 rounded-sm border border-border-strong text-fg-muted" style={hatched ? HATCH : { backgroundColor: colour || 'transparent' }} />;
}
const GROUP = { quality: 'quality', change: 'changeClass', land_cover: 'cover' };

export function Legend({ legend, name }) {
  const { G } = useObservatoryTexts();
  if (!legend) return null;
  const missing = <li className="inline-flex items-center gap-2"><Swatch hatched />{G('kind.MISSING')}</li>;
  if (legend.kind === 'scale') {
    const [first, last] = [legend.stops[0].value, legend.stops.at(-1).value];
    const colours = legend.stops.map((s) => `${s.colour} ${((s.value - first) / (last - first)) * 100}%`).join(', ');
    return (
      <div aria-label={G('legend')} role="group" data-legend={name} className="max-w-md space-y-1 text-caption text-fg-secondary">
        <div aria-hidden="true" className="h-3 rounded-sm border border-border-strong" style={{ backgroundImage: `linear-gradient(to right, ${colours})` }} />
        <div className="flex justify-between tabular-nums">{legend.stops.map((s) => <span key={s.value}>{s.value}</span>)}</div>
        <ul>{missing}</ul>
      </div>);
  }
  return (
    <ul aria-label={G('legend')} data-legend={name} className="flex flex-wrap gap-x-5 gap-y-1 text-caption text-fg-secondary">
      {legend.items.filter((i) => i.colour).map((i) => <li key={i.code} className="inline-flex items-center gap-2"><Swatch colour={i.colour} />{G(`${GROUP[name]}.${i.code}`)}</li>)}{missing}
    </ul>);
}

const Mark = ({ source, className = '' }) => <span aria-hidden="true" className={`block h-3 w-3 border-2 border-accent ${source === 'landsat' ? 'bg-bg-surface' : 'rounded-pill bg-accent'} ${className}`} />;

/** The stored dates at their true distance. The arrow keys, the pointer and the two buttons go from image to image. */
export function TimeLine({ scenes, chosen, onChoose }) {
  const { G, day, percent } = useObservatoryTexts();
  const at = Math.max(0, scenes.findIndex((s) => s.id === chosen));
  const where = places(scenes.map((s) => s.observed_on));
  const go = (i) => onChoose(scenes[Math.max(0, Math.min(scenes.length - 1, i))].id);
  const key = (e) => {
    const next = { ArrowLeft: at - 1, ArrowDown: at - 1, ArrowRight: at + 1, ArrowUp: at + 1, Home: 0, End: scenes.length - 1 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    go(next);
  };
  const press = (e) => {
    const box = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - box.left) / box.width) * 100;
    go(where.reduce((best, v, i) => (Math.abs(v - x) < Math.abs(where[best] - x) ? i : best), 0));
  };
  const s = scenes[at];
  const text = G('time.of', { date: day(s.observed_on), source: G(`source.${s.source}`), share: percent(s.quality.valid_share) });
  return (
    <div data-time-line className="space-y-1">
      <div className="flex items-center justify-between gap-2">
        <Button size="sm" variant="ghost" disabled={at === 0} onClick={() => go(at - 1)}>← <span className="max-sm:sr-only">{G('time.previous')}</span></Button>
        <p className="text-center text-ui font-semibold tabular-nums text-fg-primary" data-shown-date={s.observed_on}>{text}</p>
        <Button size="sm" variant="ghost" disabled={at === scenes.length - 1} onClick={() => go(at + 1)}><span className="max-sm:sr-only">{G('time.next')}</span> →</Button>
      </div>
      <div className="px-2">
        <div role="slider" tabIndex={0} aria-label={G('time.label')} aria-valuemin={1} aria-valuemax={scenes.length} aria-valuenow={at + 1} aria-valuetext={text} onKeyDown={key} onClick={press} className="relative h-11 cursor-pointer">
          <span aria-hidden="true" className="absolute inset-x-0 top-1/2 h-px bg-border-strong" />
          {scenes.map((x, i) => (
            <span key={x.id} className={`absolute top-1/2 -translate-x-1/2 -translate-y-1/2 ${i === at ? 'z-[1] rounded-pill ring-2 ring-fg-primary ring-offset-4 ring-offset-bg-canvas' : ''} ${x.state === 'QUALITY_FAILED' ? 'opacity-40' : ''}`} style={{ left: `${where[i]}%` }}><Mark source={x.source} /></span>))}
        </div>
        <div aria-hidden="true" className="flex justify-between text-caption tabular-nums text-fg-muted"><span>{String(scenes[0].observed_on).slice(0, 4)}</span><span>{String(scenes.at(-1).observed_on).slice(0, 4)}</span></div>
      </div>
      <p className="text-caption text-fg-secondary">{G('time.only')}{s.state === 'QUALITY_FAILED' && <strong className="ml-1 text-status-danger">{G('time.failed')}.</strong>}</p>
    </div>);
}

/** Averages on the stored dates. Only clear dates of one satellite that follow each other are joined. */
export function SeriesChart({ series, chosen, onChoose }) {
  const { G, day, percent } = useObservatoryTexts();
  const [at, setAt] = useState(null);
  const { points } = series;
  const scale = axis(points.flatMap((p) => [p.p10, p.p90]));
  if (!scale) return <p className="text-ui text-fg-secondary">{G('series.gap')}</p>;
  const x = places(points.map((p) => p.date)).map((v) => 3 + v * 0.94);
  const y = (v) => 100 - ((v - scale.min) / (scale.max - scale.min)) * 100;
  const joined = points.flatMap((p, i) => {
    const before = points.slice(0, i).findLastIndex((q) => q.source === p.source);
    return before >= 0 && p.mean !== null && points[before].mean !== null ? [[before, i]] : [];
  });
  const now = at ?? Math.max(0, points.findIndex((p) => p.scene_id === chosen));
  const say = (p) => G('series.describe', { date: day(p.date), source: G(`source.${p.source}`), value: p.mean === null ? G('series.none') : twoPlaces(p.mean) });
  const key = (e) => {
    const next = { ArrowLeft: now - 1, ArrowDown: now - 1, ArrowRight: now + 1, ArrowUp: now + 1, Home: 0, End: points.length - 1 }[e.key];
    if (next === undefined && e.key !== 'Enter') return;
    e.preventDefault();
    if (e.key === 'Enter') onChoose(points[now].scene_id); else setAt(Math.max(0, Math.min(points.length - 1, next)));
  };
  const nearest = (e) => {
    const box = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - box.left) / box.width) * 100;
    return x.reduce((best, v, i) => (Math.abs(v - px) < Math.abs(x[best] - px) ? i : best), 0);
  };
  return (
    <div className="space-y-3">
      <ChartFrame title={G('series.title')} unit={G('series.axis')} source={`${series.formula}. ${series.source}`} period={`${day(points[0].date)} – ${day(points.at(-1).date)}`} data-series-chart
        legend={<ul className="flex flex-wrap gap-x-5 gap-y-1 text-caption text-fg-secondary">{[...new Set(points.map((p) => p.source))].map((s) => <li key={s} className="inline-flex items-center gap-2"><Mark source={s} />{G(`source.${s}`)}</li>)}
          {points.some((p) => p.mean === null) && <li className="inline-flex items-center gap-2"><Swatch hatched />{G('series.none')}</li>}</ul>}>
        <div className="flex gap-2">
          <div aria-hidden="true" className="relative h-44 w-10 shrink-0 text-right text-caption tabular-nums text-fg-muted">{scale.ticks.map((v) => <span key={v} className="absolute right-0 -translate-y-1/2" style={{ top: `${y(v)}%` }}>{v.toFixed(1)}</span>)}</div>
          <div role="slider" tabIndex={0} aria-label={G('series.title')} aria-valuemin={1} aria-valuemax={points.length} aria-valuenow={now + 1} aria-valuetext={say(points[now])} onKeyDown={key} onBlur={() => setAt(null)}
            onPointerMove={(e) => setAt(nearest(e))} onPointerLeave={() => setAt(null)} onClick={(e) => onChoose(points[nearest(e)].scene_id)} className="relative h-44 min-w-0 flex-1 cursor-pointer touch-pan-y text-accent">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-0 h-full w-full overflow-visible">
              {scale.ticks.map((v) => <path key={v} d={`M0 ${y(v)}H100`} className="text-border-subtle" stroke="currentColor" strokeWidth="1" vectorEffect="non-scaling-stroke" />)}
              {joined.map(([a, b]) => <path key={b} d={`M${x[a]} ${y(points[a].mean)}L${x[b]} ${y(points[b].mean)}`} fill="none" stroke="currentColor" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />)}
              {points.map((p, i) => (p.mean === null ? null : <path key={p.scene_id} d={`M${x[i]} ${y(p.p10)}V${y(p.p90)}`} stroke="currentColor" strokeWidth="5" opacity="0.28" vectorEffect="non-scaling-stroke" />))}
            </svg>
            {points.map((p, i) => (p.mean === null
              ? <span key={p.scene_id} aria-hidden="true" className="absolute inset-y-0 w-2 -translate-x-1/2 text-fg-muted opacity-60" style={{ left: `${x[i]}%`, ...HATCH }} />
              : <span key={p.scene_id} className={`absolute -translate-x-1/2 -translate-y-1/2 ${p.scene_id === chosen ? 'rounded-pill ring-2 ring-fg-primary ring-offset-2 ring-offset-bg-surface' : ''}`} style={{ left: `${x[i]}%`, top: `${y(p.mean)}%` }}><Mark source={p.source} /></span>))}
          </div>
        </div>
        <p aria-hidden="true" className="min-h-[1.25rem] pl-12 text-caption tabular-nums text-fg-secondary">{say(points[now])}</p>
      </ChartFrame>
      {points.some((p) => p.mean === null) && <p className="text-caption text-fg-secondary">{G('series.gap')}</p>}
      {series.sensors_mixed && <p className="text-caption text-fg-secondary">{G('series.mixed')}</p>}
      <details className="text-ui"><summary className="cursor-pointer py-2 font-medium text-fg-primary">{G('series.asTable')}</summary>
        <Table caption={G('table', { name: G('series.asTable') })} rows={points} rowKey="scene_id" narrow columns={[
          { key: 'date', label: G('series.date'), render: (p) => <>{day(p.date)}<span className="block text-caption text-fg-muted">{G(`source.${p.source}`)}</span></> },
          { key: 'mean', label: G('series.value'), align: 'right', render: (p) => (p.mean === null ? G('series.none') : twoPlaces(p.mean)) },
          { key: 'range', label: G('series.range'), align: 'right', render: (p) => (p.mean === null ? '—' : `${twoPlaces(p.p10)} – ${twoPlaces(p.p90)}`) },
          { key: 'share', label: G('series.usable'), align: 'right', render: (p) => `${percent(p.valid_share)} %` }]} /></details>
    </div>);
}

/** Hectares by class, with the colours of the picture. */
export function Hectares({ title, rows, group, legend, total }) {
  const { G } = useObservatoryTexts();
  const colour = Object.fromEntries((legend?.items || []).map((i) => [i.code, i.colour]));
  const list = Object.entries(rows).filter(([, ha]) => ha > 0).map(([id, ha]) => ({ id, ha }));
  return <Table caption={G('table', { name: title })} rows={list} narrow rowProps={(r) => ({ 'data-class': r.id })} columns={[
    { key: 'id', label: G('change.class'), render: (r) => <span className="inline-flex items-center gap-2"><Swatch colour={colour[r.id]} hatched={['UNKNOWN', 'NO_DATA'].includes(r.id)} />{G(`${group}.${r.id}`)}</span> },
    { key: 'ha', label: G('change.hectares'), align: 'right', render: (r) => <span className="tabular-nums">{hectares(r.ha)}</span> },
    { key: 'share', label: G('change.share'), align: 'right', render: (r) => <span className="tabular-nums">{((r.ha / total) * 100).toFixed(1)} %</span> }]} />;
}
