'use client';

// One facility at a glance: how much, how high, where it went, and every meter at the same instant.
import { useMemo, useState } from 'react';
import { MetricValue } from '../../../../components/ui/Metric';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { formatDates } from '../../../../lib/format';
import { Button, Loading, Panel, useEsgData } from '../ui';
import { TONE, figure, flow, newest, openCount, troubleFirst, percent, rateUnit, shownUnit, stepAt, stepFor, steps, worst } from './monitoringModel';
import { Chip, Curve, Dates, HATCH, OpenIncidents, Simulated, useReports } from './parts';
import { METERS, useMonitoringTexts } from './texts';

const STRIPS = 12; // ponytail: every strip is a calculation of the service; more of them come with a button

export default function SiteView({ facility, zone, range, points, devices, choosePoint, showIncidents }) {
  const { M, language, when } = useMonitoringTexts();
  const [time, setTime] = useState(null);
  const [all, setAll] = useState(false);
  const step = stepFor(range);
  const roots = points.filter((p) => p.depth === 0 && p.nature === 'COUNTER');
  const main = roots.find((p) => p.kind === 'electricity_energy') || roots[0];
  const second = roots.find((p) => p !== main);
  const period = formatDates(range.start, range.end, language);
  const shown = all ? points : points.slice(0, STRIPS);
  const reports = useReports([...new Set([...shown, main, second].filter((p) => p && p.nature !== 'STATE').map((p) => p.id))], range, step, newest(points));
  const clock = shown.map((p) => reports[p.id]?.data).find((r) => r?.parts.length);
  const heard = points.filter((p) => p.contact === 'HEARD').length;
  return (
    <div className="space-y-10">
      <section aria-label={M('site.figures')} className="grid gap-x-10 gap-y-6 sm:grid-cols-2 xl:grid-cols-[1.4fr_1.4fr_1fr_1fr]" data-site-figures>
        {main && <Amount point={main} report={reports[main.id]} zone={zone} peak />}
        {second && <Amount point={second} report={reports[second.id]} zone={zone} size="lead" />}
        <div className="space-y-2">
          <MetricValue label={M('site.heard')} size="lead" value={`${heard} / ${points.length}`} />
          <Gateways devices={devices} zone={zone} when={when} />
        </div>
      </section>
      <Attention {...{ points, devices, showIncidents }} />
      <Flows {...{ facility, range, choosePoint, period }} />
      <Panel title={M('site.strips')} description={M('site.stripsNote')} data-strips>
        <div className="space-y-1">
          <div onPointerLeave={() => setTime(null)}>
            {shown.map((p) => <Strip key={p.id} point={p} report={reports[p.id]} {...{ time, setTime, choosePoint, zone }} />)}
          </div>
          {clock && <Scrubber report={clock} {...{ step, time, setTime, zone }} />}
          {points.length > STRIPS && !all && <Button onClick={() => setAll(true)}>{M('site.more', { count: points.length - STRIPS })}</Button>}
        </div>
      </Panel>
    </div>
  );
}

/** What needs a look, before anything else is read: each meter or gateway with open incidents leads to them. */
function Attention({ points, devices, showIncidents }) {
  const { M } = useMonitoringTexts();
  const list = troubleFirst([...points, ...devices].filter((x) => openCount(x.incidents)));
  return (
    <section aria-label={M('site.toIncidents')} data-attention={list.length} className="flex flex-wrap items-baseline gap-x-6 gap-y-2 border-y border-border-subtle py-3">
      <h2 className="text-ui font-semibold text-fg-primary">{M('site.toIncidents')}</h2>
      {list.length === 0 ? <StatusChip tone="neutral">{M('site.noIncident')}</StatusChip> : (
        <ul className="flex flex-wrap gap-x-6 gap-y-2">{list.slice(0, 6).map((x) => (
          <li key={x.id} className="flex items-baseline gap-2"><Button variant="link" className="!min-h-0" onClick={() => showIncidents(x.id)}>{x.name}</Button>
            <StatusChip tone={TONE.severity[worst(x.incidents)]}>{M(`severity.${worst(x.incidents)}`)}{openCount(x.incidents) > 1 ? ` (${openCount(x.incidents)})` : ''}</StatusChip></li>))}
          {list.length > 6 && <li><Button variant="link" className="!min-h-0" onClick={() => showIncidents('')}>{M('site.more', { count: list.length - 6 })}</Button></li>}
        </ul>)}
    </section>
  );
}

/** What one supply meter counted in the period. A part that was not measured is said beside it, never filled in. */
function Amount({ point, report, zone, peak, size = 'hero' }) {
  const { M, when } = useMonitoringTexts();
  const s = report?.data?.summary;
  const none = report ? report.error || M('site.nothing') : '…';
  return (
    <>
      <MetricValue label={M('site.counted', { name: point.name })} size={size} value={s?.amount && Number(s.measured_share) > 0 ? figure(s.amount) : null} unit={shownUnit(point.base)} missing={none} data-site-amount={s?.amount || ''}
        note={s && <span className="flex flex-wrap items-center gap-x-3 gap-y-1">{point.simulated && <Simulated />}{s.complete ? M('site.complete') : M('site.measured', { share: percent(s.measured_share) })}</span>} />
      {peak && <MetricValue label={M('site.peak')} size="lead" value={s?.peak ? figure(s.peak) : null} unit={rateUnit(point.nature, point.base)} missing={none}
        note={s?.peak_at && <>{when(s.peak_at, zone)}{s.quarters_not_measured > 0 && <span className="block text-caption">{M('site.peakUnsure', { count: s.quarters_not_measured })}</span>}</>} />}
    </>
  );
}

function Gateways({ devices, zone, when }) {
  const { M } = useMonitoringTexts();
  return devices.filter((d) => d.role === 'GATEWAY' && d.state !== 'REMOVED').slice(0, 3).map((d) => (
    <p key={d.id} className="text-ui text-fg-secondary" data-gateway={d.health?.contact}><Chip group="contact" value={d.health?.contact || 'NEVER_HEARD'} /><span className="block text-caption">{d.health?.last_message_at ? M('site.lastMessage', { name: d.name, at: when(d.health.last_message_at, zone) }) : d.name}{d.simulated && d.health?.contact === 'SILENT' && <span className="block">{M('site.silentSimulated')}</span>}</span></p>));
}

/** Where the amount of a meter went: to the meters behind it, and the rest that none of them measured. */
function Flows({ facility, range, choosePoint, period }) {
  const { M } = useMonitoringTexts();
  const balance = useEsgData(`${METERS}/balance?${new URLSearchParams({ facility_id: facility.id, start: range.start, end: range.end })}`);
  const items = balance.data?.items || [];
  if (balance.data && !items.length) return null;
  return (
    <Panel title={M('flow.title')} description={M('flow.note')} data-flows>
      <Loading tall state={balance} empty=""><div className="space-y-8">{items.map((item) => <Flow key={item.point_id} {...{ item, choosePoint, period }} />)}</div></Loading>
    </Panel>
  );
}

const SLOT = 68;

function Flow({ item, choosePoint, period }) {
  const { M } = useMonitoringTexts();
  const [near, setNear] = useState(null);
  const f = flow(item);
  const unit = shownUnit(item.unit);
  if (!f) return <p className="text-ui text-fg-secondary">{M('flow.nothing', { name: item.name })}</p>;
  const height = f.targets.length * SLOT;
  const ribbon = (t) => `M0 ${t.from * 100}C50 ${t.from * 100} 50 ${t.y * 100} 100 ${t.y * 100}V${(t.y + t.h) * 100}C50 ${(t.y + t.h) * 100} 50 ${(t.from + t.h) * 100} 0 ${(t.from + t.h) * 100}Z`;
  return (
    <figure data-flow={item.point_id} className="space-y-3">
      <figcaption className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <span className="text-ui font-semibold text-fg-primary">{item.name}: {figure(item.amount)} {unit}{item.simulated && <Simulated className="ml-2 align-middle" />}</span>
        <span className="text-caption text-fg-muted">{period}</span>
      </figcaption>
      <div className="grid grid-cols-[minmax(4rem,1fr)_minmax(10rem,1.3fr)] gap-x-3 sm:grid-cols-[minmax(8rem,2fr)_minmax(16rem,1.4fr)]" style={{ height }}>
        <div aria-hidden="true" className="relative">
          <span className="absolute left-0 w-2 rounded-l-sm bg-accent" style={{ top: `${f.whole.y * 100}%`, height: `${f.whole.h * 100}%` }} />
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-y-0 left-2 h-full w-[calc(100%-1rem)] text-accent">
            {f.targets.map((t) => <path key={t.id || 'rest'} d={ribbon(t)} fill="currentColor" className={t.id ? '' : 'text-fg-muted'} opacity={near === (t.id || 'rest') ? 0.45 : 0.2} />)}
          </svg>
          {f.targets.map((t) => <span key={t.id || 'rest'} className={`absolute right-0 min-h-px w-2 rounded-r-sm ${t.id ? 'bg-accent' : 'text-fg-muted'}`} style={{ top: `${t.y * 100}%`, height: `${t.h * 100}%`, ...(t.id ? {} : HATCH) }} />)}
        </div>
        <ul className="grid" style={{ gridTemplateRows: `repeat(${f.targets.length}, ${SLOT}px)` }}>
          {f.targets.map((t) => (
            <li key={t.id || 'rest'} data-flow-part={t.id || 'rest'} className="flex min-w-0 flex-col justify-center" onPointerEnter={() => setNear(t.id || 'rest')} onPointerLeave={() => setNear(null)}>
              {t.id ? <Button variant="link" className="!min-h-0 w-fit max-w-full truncate text-left" onFocus={() => setNear(t.id)} onBlur={() => setNear(null)} onClick={() => choosePoint(t.id)}>{t.name}</Button>
                : <span className="text-ui font-medium text-fg-primary">{M('flow.rest')}</span>}
              <span className="text-caption tabular-nums text-fg-secondary">{figure(t.amount)} {unit} ({percent(t.part)} %){t.share < 1 ? `, ${M('flow.measured', { share: percent(t.share) })}` : ''}</span>
            </li>))}
        </ul>
      </div>
      {item.verdict !== 'REST_NOT_MEASURED_SEPARATELY' && <StatusChip tone={item.verdict === 'PARTS_EXCEED_WHOLE' ? 'danger' : 'neutral'} className="!whitespace-normal">{M(`flow.${item.verdict}`)}</StatusChip>}
    </figure>
  );
}

/** One meter as a line of the common picture: name and state, its curve, and its value at the chosen instant. */
function Strip({ point, report, time, setTime, choosePoint, zone }) {
  const { M, when } = useMonitoringTexts();
  const rows = useMemo(() => steps(report?.data), [report?.data]);
  const chosen = rows[stepAt(rows, time)];
  const unit = rateUnit(point.nature, point.base);
  return (
    <div data-strip-row={point.code} className="grid gap-x-5 gap-y-1 border-t border-border-subtle py-3 first:border-0 sm:grid-cols-[13rem_minmax(0,1fr)_8.5rem] sm:items-center">
      <div className="min-w-0" style={{ paddingLeft: `${Math.min(point.depth, 4) * 0.875}rem` }}>
        <Button variant="link" className="!min-h-0 max-w-full text-left" onClick={() => choosePoint(point.id)}>{point.name}</Button>
        <p className="text-caption text-fg-secondary">{point.last_at ? M('site.lastReading', { at: when(point.last_at, zone) }) : M('site.noReading')}</p>
        {(point.contact !== 'HEARD' || worst(point.incidents)) && <div className="flex flex-wrap gap-x-3 text-caption [&_*]:text-caption">{point.contact !== 'HEARD' && <Chip group="contact" value={point.contact} />}<OpenIncidents incidents={point.incidents} /></div>}
      </div>
      {point.nature === 'STATE' ? <p className="text-ui text-fg-secondary">{M('site.stateOnly')}</p>
        : report?.data ? <Curve small report={report.data} time={time} onTime={setTime} /> : report?.error ? <p className="text-caption text-status-danger">{report.error}</p> : <div className="h-14 rounded-control bg-bg-muted" aria-busy="true" />}
      <p className="text-ui tabular-nums text-fg-primary sm:text-right" data-strip-value>
        {time !== null && chosen ? (chosen.value === null ? <span className="text-fg-secondary">{M('chart.notMeasured')}</span> : `${figure(chosen.value)} ${unit}`)
          : <span className="text-caption text-fg-secondary">{rows.length > 0 && M('site.upTo', { value: figure(rows.reduce((m, r) => Math.max(m, r.value ?? 0), 0)), unit })}</span>}
      </p>
    </div>
  );
}

/** One slider for all strips: a finger, a mouse or the arrow keys choose the instant. */
function Scrubber({ report, step, time, setTime, zone }) {
  const { M, when } = useMonitoringTexts();
  const rows = useMemo(() => steps(report), [report]);
  const i = stepAt(rows, time);
  const r = rows[i];
  const text = r ? (step === 'day' ? when(r.start, zone, 'day') : `${when(r.start, zone)}–${when(r.end, zone, 'time')}`) : M('site.noInstant');
  return (
    <div className="grid gap-x-5 border-t border-border-strong pt-3 sm:grid-cols-[13rem_minmax(0,1fr)_8.5rem]">
      <label htmlFor="monitoring-instant" className="text-ui font-medium text-fg-primary">{M('site.instant')}<span className="block text-caption font-normal tabular-nums text-fg-secondary" data-instant>{text}</span></label>
      <div className="min-w-0">
        <input id="monitoring-instant" type="range" min={0} max={rows.length - 1} step={1} value={i < 0 ? rows.length - 1 : i} aria-valuetext={text} className="cos-range block min-h-[44px] w-full sm:min-h-[24px]"
          onChange={(e) => { const x = rows[Number(e.target.value)]; setTime((x.from + x.to) / 2); }} />
        <Dates rows={rows} zone={zone} when={when} />
      </div>
    </div>
  );
}
