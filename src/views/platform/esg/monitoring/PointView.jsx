'use client';

// One meter: its curve, the hours it is used in, what is wrong with its readings, how it is set up, and the readings themselves.
import { useMemo, useState } from 'react';
import { MetricValue } from '../../../../components/ui/Metric';
import { ProgressSegments } from '../../../../components/ui/charts/ProgressSegments';
import { ChartFrame } from '../../../../components/ui/charts/ChartFrame';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { formatDates } from '../../../../lib/format';
import { Button, Loading, Panel, Select, Table, personName, useEsgData } from '../ui';
import { TONE, daysIn, figure, heat, localDay, newest, openCount, percent, rateUnit, shownUnit, stepFor, steps } from './monitoringModel';
import { Chip, Curve, HATCH, OpenIncidents, Simulated, useReports } from './parts';
import { Decision } from './Decision';
import { SettingForm } from './RegisterForms';
import { METERS, useMonitoringTexts } from './texts';

export default function PointView({ point, points, devices, range, zone, can, me, now, choosePoint, chooseRange, show, showIncidents, reload }) {
  const { M, language, when } = useMonitoringTexts();
  const [time, setTime] = useState(null);
  const [raw, setRaw] = useState(null);
  const step = stepFor(range);
  const answer = useReports([point.id], range, step, newest([point]))[point.id];
  const report = answer?.data;
  // The experimental rule reads fourteen weeks more. The figures do not wait for it, and it is asked only where a person switched it on.
  const rule = useEsgData(report?.setting?.content?.unusual ? `${METERS}/points/${point.id}/unusual?${new URLSearchParams({ start: range.start, end: range.end })}` : null);
  const r = useMemo(() => (report && rule.data ? { ...report, flags: [...report.flags, ...rule.data.flags], unusual: rule.data.unusual } : report), [report, rule.data]);
  const s = r?.summary;
  const period = formatDates(range.start, range.end, language);
  const device = devices.find((d) => d.id === point.device_id);
  const above = points.find((p) => p.id === point.parent_id);
  const below = points.filter((p) => p.parent_id === point.id);
  const rate = rateUnit(point.nature, point.base);
  const openDay = (iso) => { const day = localDay(iso, zone); setTime(null); chooseRange({ start: day, end: day }); };
  return (
    <div className="space-y-10">
      <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
        <div className="w-full sm:w-80"><Select label={M('meter.choose')} value={point.id} onChange={(e) => choosePoint(e.target.value, null)} options={points.map((p) => [p.id, `${'– '.repeat(p.depth)}${p.name} (${p.code})`])} /></div>
        <p className="flex flex-wrap items-center gap-x-4 gap-y-1 pb-2 text-ui text-fg-secondary" data-meter={point.code}>
          {point.simulated && <Simulated />}<Chip group="contact" value={point.contact} />
          <span>{point.last_at ? M('site.lastReading', { at: when(point.last_at, zone) }) : M('site.noReading')}</span>
          <OpenIncidents incidents={point.incidents} />
          {openCount(point.incidents) > 0 && <Button variant="link" className="!min-h-0" onClick={() => showIncidents(point.id)}>{M('meter.toIncidents')}</Button>}
        </p>
        {(above || below.length > 0) && (
          <nav aria-label={M('meter.neighbours')} className="flex w-full flex-wrap items-baseline gap-x-4 gap-y-1 text-ui text-fg-secondary" data-neighbours>
            {above && <span>{M('meter.inFront')} <Button variant="link" className="!min-h-0" onClick={() => choosePoint(above.id)}>{above.name}</Button></span>}
            {below.length > 0 && <span className="flex flex-wrap items-baseline gap-x-3">{M('meter.behindIt')}{below.slice(0, 8).map((p) => <Button key={p.id} variant="link" className="!min-h-0" onClick={() => choosePoint(p.id)}>{p.name}</Button>)}</span>}
          </nav>)}
      </div>
      <Loading tall state={{ data: r, error: answer?.error, loading: !answer }}>{r && (
        <>
          <section aria-label={M('site.figures')} className="grid gap-x-8 gap-y-6 sm:grid-cols-2 xl:grid-cols-[1.6fr_1fr_1fr_1fr]" data-meter-figures>
            {point.nature === 'COUNTER' && <MetricValue label={M('meter.counted')} size="hero" value={s && Number(s.measured_share) > 0 ? figure(s.amount) : null} unit={shownUnit(point.base)} missing={M('site.nothing')} data-amount={s?.amount || ''} />}
            {point.nature !== 'STATE' && <MetricValue label={M('meter.average')} size="lead" value={figure(s?.average)} unit={rate} missing={M('site.nothing')} />}
            {s && 'peak' in s && <MetricValue label={M('site.peak')} size="lead" value={figure(s.peak)} unit={rate} missing={M('site.nothing')} note={s.peak_at && when(s.peak_at, zone)} />}
            <MetricValue label={M(point.nature === 'COUNTER' ? 'meter.covered' : 'meter.measured')} size="lead" value={s ? percent(s.measured_share) : null} unit="%" missing={M('site.nothing')} note={s && !s.complete && M('meter.gapsStay')} />
            {s?.durations_s && Object.entries(s.durations_s).map(([k, v]) => <MetricValue key={k} label={M(`machine.${k}`)} value={figure(v / 3600)} unit="h" missing="—" />)}
          </section>
          {point.nature !== 'STATE' && (
            <Curve report={r} time={time} onTime={setTime} onSelect={daysIn(range) > 1 ? (row) => openDay(row.start) : undefined} title={M(`kind.${point.kind}`)} period={period} label={`${point.name}. ${M('chart.keys')}`}
              source={`${M(point.nature === 'COUNTER' ? 'chart.sourceCounter' : 'chart.sourceValue')} ${M(`chart.step.${step}`)}${daysIn(range) > 1 ? ` ${M('chart.openDay')}` : ''}`}>
              <CurveTable report={r} zone={zone} rate={rate} />
            </Curve>)}
          {step === 'hour' && point.nature !== 'STATE' && <Heat report={r} zone={zone} rate={rate} onDay={openDay} />}
          <Quality {...{ r, zone, rule }} onEvidence={(from, to) => setRaw({ from, to })} onDay={openDay} />
        </>)}</Loading>
      <Setup {...{ point, points, devices, device, can, me, zone, now, reload, show }} />
      {raw && <Readings point={point} zone={zone} from={raw.from} to={raw.to} onClose={() => setRaw(null)} />}
    </div>
  );
}

function CurveTable({ report, zone, rate }) {
  const { M, when, code } = useMonitoringTexts();
  const [open, setOpen] = useState(false);
  const rows = open ? steps(report) : [];
  return (
    <details className="text-ui" onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary className="w-fit cursor-pointer py-2 font-medium text-accent">{M('chart.table')}</summary>
      {open && <Table narrow tall caption={M('chart.table')} rows={rows} columns={[
        { key: 'start', label: M('chart.from'), render: (r) => <span className="whitespace-nowrap">{when(r.start, zone)}</span> },
        { key: 'value', label: rate, align: 'right', render: (r) => (r.value === null ? <span className="text-fg-secondary">{M('chart.notMeasured')}</span> : <span className="tabular-nums">{figure(r.value)}</span>) },
        { key: 'share', label: M('meter.measured'), align: 'right', render: (r) => <span className="tabular-nums">{percent(r.share)} %{r.reason && r.share < 1 && <span className="block text-caption text-fg-secondary">{code('why', r.reason)}</span>}</span> },
      ]} />}
    </details>
  );
}

/** Which hours of which days: a night or a day off with use stands out. One hue, dark is much; hatched is not measured. */
function Heat({ report, zone, rate, onDay }) {
  const { M, when } = useMonitoringTexts();
  const h = useMemo(() => heat(steps(report), zone), [report, zone]);
  const [said, setSaid] = useState(null);
  const strength = (v) => (h.high > h.low ? 0.06 + 0.94 * ((v - h.low) / (h.high - h.low)) : 0.5);
  const say = (r) => (r.value === null ? M('chart.sayGap', { time: when(r.start, zone), why: M('chart.notMeasured') }) : M('chart.say', { time: when(r.start, zone), value: figure(r.value), unit: rate }));
  if (h.days.length < 2) return null;
  return (
    <ChartFrame title={M('heat.title')} unit={rate} source={M('heat.note')} data-heat
      legend={<div className="flex flex-wrap items-center gap-x-5 gap-y-1 text-caption text-fg-secondary">
        <span className="inline-flex items-center gap-2 tabular-nums">{figure(h.low)}<span aria-hidden="true" className="h-2.5 w-24 rounded-sm bg-gradient-to-r from-accent/5 to-accent" />{figure(h.high)}</span>
        <span className="inline-flex items-center gap-2"><span aria-hidden="true" className="h-2.5 w-6 text-border-strong" style={HATCH} />{M('chart.gap')}</span>
        <span className="min-h-[1.25rem] text-fg-primary" aria-hidden="true">{said && say(said)}</span></div>}>
      <div className="grid gap-px" onPointerLeave={() => setSaid(null)}>
        {h.days.map((d) => (
          <div key={d.day} className="grid grid-cols-[5.5rem_minmax(0,1fr)] items-center gap-2">
            <Button variant="link" className="!min-h-0 whitespace-nowrap !text-caption tabular-nums" onClick={() => onDay(d.hours.find(Boolean).start)}>{when(d.hours.find(Boolean).start, zone, 'day')}</Button>
            <div aria-hidden="true" className="grid h-5 grid-cols-[repeat(24,minmax(0,1fr))] gap-px">
              {d.hours.map((r, i) => (r === undefined ? <span key={i} /> : r.value === null ? <span key={i} data-hour="gap" className="text-border-strong" style={HATCH} onPointerEnter={() => setSaid(r)} />
                : <span key={i} data-hour={i} className="bg-accent" style={{ opacity: strength(r.value) }} onPointerEnter={() => setSaid(r)} />))}
            </div>
          </div>))}
        <div aria-hidden="true" className="grid grid-cols-[5.5rem_minmax(0,1fr)] gap-2 text-caption tabular-nums text-fg-muted"><span /><div className="grid grid-cols-4">{['00:00', '06:00', '12:00', '18:00'].map((x) => <span key={x}>{x}</span>)}</div></div>
      </div>
    </ChartFrame>
  );
}

/** How far the readings can be used, what the rules found, and which rules could not be applied. */
function Quality({ r, zone, rule, onEvidence, onDay }) {
  const { M, when, code } = useMonitoringTexts();
  const states = ['VALID', 'NOT_CALIBRATED', 'SUSPECT', 'INVALID'].map((id) => ({ id, label: M(`quality.${id}`), count: r.states[id] || 0, tone: TONE.quality[id] }));
  const found = [...r.findings.filter((f) => f.code !== 'NOT_CALIBRATED').map((f) => ({ ...f, id: `${f.code}${f.start}`, text: `finding.${f.code}` })),
    ...r.flags.map((f) => ({ ...f, id: `${f.rule}${f.start}`, code: f.rule, count: f.hours, text: `finding.${f.rule}` }))].sort((a, b) => (a.start < b.start ? 1 : -1));
  return (
    <Panel title={M('qualityPart.title')} description={M('qualityPart.note')} data-quality actions={r.readings > 0 && <Button onClick={() => onEvidence(r.summary.start, r.summary.end)}>{M('qualityPart.readings')}</Button>}>
      <ProgressSegments title={M('qualityPart.states')} unit={M('qualityPart.count', { count: r.readings || 0 })} segments={states} source={r.simulated ? M('qualityPart.simulated') : M('qualityPart.calibrated')} />
      {found.length === 0 ? <p className="text-ui text-fg-secondary">{M('qualityPart.none')}</p> : (
        <Table caption={M('table', { what: M('qualityPart.found') })} rows={found} rowProps={(f) => ({ 'data-finding': f.code })} columns={[
          { key: 'code', label: M('qualityPart.found'), render: (f) => <><span className="font-medium">{code('finding', f.code)}</span>{f.experimental && <span className="block text-caption text-fg-secondary">{M('qualityPart.experimental')}</span>}</> },
          { key: 'start', label: M('chart.from'), render: (f) => <span className="whitespace-nowrap tabular-nums">{when(f.start, zone)}</span> },
          { key: 'end', label: M('chart.to'), render: (f) => <span className="whitespace-nowrap tabular-nums">{when(f.end, zone)}</span> },
          { key: 'look', label: M('qualityPart.look'), hideLabel: true, render: (f) => <Button size="sm" aria-label={M('qualityPart.lookAt', { what: code('finding', f.code), at: when(f.start, zone) })} onClick={() => onDay(f.start)}>{M('qualityPart.look')}</Button> },
        ]} />)}
      {r.setting?.content.unusual && <Loading state={rule} />}
      {r.unusual && <p className="max-w-prose text-ui text-fg-secondary" data-self-test={r.unusual.judges ? 'judges' : 'silent'}>{r.unusual.tested ? M(r.unusual.judges ? 'qualityPart.selfJudges' : 'qualityPart.selfSilent', { high: percent(r.unusual.noticed_high), low: percent(r.unusual.noticed_low), flags: figure(r.unusual.flags_a_week) }) : M('qualityPart.selfUntested')} {M('qualityPart.experimental')}</p>}
      {r.not_judged.length > 0 && <p className="text-ui text-fg-secondary" data-not-judged>{M('qualityPart.notJudged', { rules: r.not_judged.map((c) => code('finding', c)).join(', ') })}</p>}
    </Panel>
  );
}

/** Settings are versions with a date. A changed limit never changes what the past says. */
function Setup({ point, points, devices, device, can, me, zone, now, reload, show }) {
  const { M, t, when } = useMonitoringTexts();
  const [form, setForm] = useState(false);
  const detail = useEsgData(`${METERS}/points/${point.id}`);
  const settings = detail.data?.settings || [];
  const changed = () => { setForm(false); detail.reload(); reload(); };
  const name = (list, id) => list.find((x) => x.id === id)?.name || '—';
  return (
    <Panel title={M('setup.title')} description={M('setup.note')} data-setup actions={can.write && !form && <Button onClick={() => setForm(true)}>{M('setup.propose')}</Button>}>
      {form && <SettingForm {...{ point, points, devices, zone, now }} last={settings.find((s) => s.state === 'APPROVED')} onDone={changed} onCancel={() => setForm(false)} />}
      <Loading state={detail}>
        {settings.length === 0 ? <p className="text-ui text-fg-secondary">{M('setup.none')}</p> : settings.map((s) => (
          <article key={s.id} data-setting={s.state} className="space-y-3 border-t border-border-subtle pt-4">
            <div className="flex flex-wrap items-center gap-x-5 gap-y-1"><h3 className="text-base font-semibold text-fg-primary">{M('setup.version', { version: s.version })}</h3><Chip group="decision" value={s.state} /><span className="text-ui text-fg-secondary">{M('setup.since', { at: when(s.valid_from, zone, 'full') })}</span></div>
            <FactList>
              <Fact label={M('setup.device')}>{name(devices, s.device_id)}</Fact>
              <Fact label={M('setup.above')}>{s.parent_id ? name(points, s.parent_id) : M('setup.supply')}</Fact>
              {Object.entries(s.content).filter(([, v]) => !(Array.isArray(v) && !v.length)).map(([k, v]) => <Fact key={k} label={M(`content.${k}`)}><Content k={k} v={v} unit={rateUnit(point.nature, point.base)} /></Fact>)}
              <Fact wide label={M('setup.reason')}>{s.reason} ({personName(s.created_by, t)})</Fact>
            </FactList>
            {s.state === 'WAITING' && can.review && <Decision path={`${METERS}/settings/${s.id}/decision`} own={s.created_by === me} onDone={changed} />}
          </article>))}
        {device && <Button variant="link" onClick={() => show('devices')}>{M('setup.toDevices')}</Button>}
      </Loading>
    </Panel>
  );
}

function Content({ k, v, unit }) {
  const { M } = useMonitoringTexts();
  if (k === 'days_off') return v.map((d) => M(`weekday.${d}`)).join(', ');
  if (k === 'holidays') return v.join(', ');
  if (typeof v === 'boolean') return M(v ? 'yes' : 'no');
  if (k === 'every_s' || k === 'stuck_after_s') return M('minutes', { count: figure(v / 60) });
  if (k === 'opens' || k === 'closes') return `${String(v).padStart(2, '0')}:00`;
  return ['most', 'least', 'step', 'high', 'low', 'idle'].includes(k) ? `${figure(v)} ${unit}` : String(v);
}

/** The evidence: every reading as it was sent, in which message, and what became of it. */
export function Readings({ point, zone, from, to, onClose }) {
  const { M, when } = useMonitoringTexts();
  const [start, setStart] = useState(from);
  const found = useEsgData(`${METERS}/points/${point.id}/readings?${new URLSearchParams({ start, end: to, limit: 200 })}`);
  const d = found.data;
  return (
    <EvidenceDrawer onClose={onClose} title={M('readings.title')} subtitle={`${point.name}, ${when(start, zone, 'full')}`} data-readings>
      <Loading tall state={found} empty={M('readings.none')}>{d && (
        <EvidenceSection title={M('readings.asSent')}>
          <p className="text-ui text-fg-secondary">{M('readings.note')}</p>
          {d.simulated && <Simulated />}
          <Table narrow caption={M('table', { what: M('readings.asSent') })} rowKey="at" rows={d.items} columns={[
            { key: 'at', label: M('readings.time'), render: (r) => <span className="whitespace-nowrap tabular-nums">{when(r.at, zone)}</span> },
            { key: 'value', label: d.unit, align: 'right', render: (r) => <span className="break-all tabular-nums" data-raw-value>{r.value}</span> },
            { key: 'state', label: M('readings.state'), render: (r) => <><Chip group="quality" value={r.state} /><span className="block break-all text-caption text-fg-secondary">{M('readings.batch', { batch: r.batch })}{r.grade === 'SIGNED' ? `, ${M('readings.signed')}` : ''}</span></> },
          ]} />
          {d.more && <Button onClick={() => setStart(d.items.at(-1).at)}>{M('readings.next')}</Button>}
        </EvidenceSection>)}</Loading>
    </EvidenceDrawer>
  );
}
