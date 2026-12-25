'use client';

// What is written beside the map: the facts, the request and the result of one place, and the reading of one point.
import React, { useState } from 'react';
import { Button } from '../../components/ui/Button';
import { Fact, FactList } from '../../components/ui/EvidenceDrawer';
import { Combobox, DateRangePicker, Input } from '../../components/ui/Fields';
import { StatusChip } from '../../components/ui/StatusChip';
import { formatDates, formatMoment } from '../../lib/format';
import { LAYER_CONFIG } from './constants/layerConfig';

const isNumber = (v) => typeof v === 'number' && Number.isFinite(v);

/** A figure with its unit, or the words for a missing one. Never a zero or a sample standing in. */
export const figure = (value, unit, digits, missing) => (isNumber(value) ? `${value.toLocaleString('en-US', { maximumFractionDigits: digits })}${unit ? ` ${unit}` : ''}` : missing);

export const Section = ({ title, children, ...rest }) => (
  <section aria-label={title} className="border-t border-border-subtle pt-5" {...rest}>
    <h2 className="mb-3 text-base font-semibold text-fg-primary">{title}</h2>
    {children}
  </section>
);

/** `range` is a text, null when an estimate came without one, or absent for something that is not an estimate. */
function Figures({ rows, text, caption }) {
  return (
    <table className="w-full text-left text-ui">
      <caption className="sr-only">{caption}</caption>
      <thead className="sr-only"><tr><th scope="col">{text.columns.figure}</th><th scope="col">{text.columns.value}</th></tr></thead>
      <tbody>
        {rows.map(({ key, value, range }) => (
          <tr key={key} className="border-b border-border-subtle align-top last:border-0">
            <th scope="row" className="py-2.5 pr-3 font-medium text-fg-primary">{text.figures[key][0]}<span className="block text-caption font-normal text-fg-secondary">{text.figures[key][1]}</span></th>
            <td className="py-2.5 text-right tabular-nums text-fg-primary">
              <span data-figure={key} className="block font-semibold">{value}</span>
              {range !== undefined && <span className="block text-caption text-fg-secondary">{range ?? text.noRange}</span>}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function JobResult({ job, text, lang }) {
  const r = job.result ?? {};
  const f = (value, unit, digits) => figure(value, unit, digits, text.notReported);
  const range = (low, high, unit) => (isNumber(low) && isNumber(high) ? `${f(low, '', 1)} – ${f(high, unit, 1)}` : null);
  const scenes = job.provenance?.satellite_scene_ids?.length;
  return (
    <div data-atlas-result={job.id} className="space-y-5">
      <p role="note" className={`border-l-4 pl-3 text-ui text-fg-primary ${job.eo_pixel_verified ? 'border-accent' : 'border-status-warning'}`}>{job.eo_pixel_verified ? text.pixelsUsed : text.pixelsNotUsed}</p>
      <Figures text={text} caption={text.result} rows={[
        { key: 'area', value: f(r.forest_area_ha, text.hectares, 1) },
        { key: 'ndvi', value: f(r.avg_ndvi, '', 3) },
        { key: 'biomass', value: f(r.estimated_biomass, 'Mg/ha', 1), range: range(r.biomass_lower_90, r.biomass_upper_90, 'Mg/ha') },
        { key: 'carbon', value: f(r.estimated_carbon, 'tC/ha', 1), range: range(r.carbon_lower_90, r.carbon_upper_90, 'tC/ha') },
        { key: 'co2', value: f(r.tonnes_co2e, 'tCO₂e', 0), range: null },
        { key: 'baseline', value: f(job.baseline?.counterfactual_carbon_tc_ha, 'tC/ha', 1), range: null },
      ]} />
      <FactList>
        <Fact label={text.period}>{job.start_date && job.end_date ? formatDates(job.start_date, job.end_date, lang) : text.notReported}</Fact>
        <Fact label={text.requested}>{job.created_at ? formatMoment(job.created_at, lang, 'day') : text.notReported}</Fact>
        <Fact label={text.source}>{job.data_source || text.notReported}</Fact>
        <Fact label={text.scenes}>{scenes ? scenes.toLocaleString('en-US') : text.notReported}</Fact>
        <Fact label={text.model}>{[job.provenance?.model_type, job.provenance?.model_version].filter(Boolean).join(' ') || text.notReported}</Fact>
        <Fact label={text.trainedOn}>{job.provenance?.model_trained_on || text.notReported}</Fact>
        <Fact label={text.baselineOrigin}>{job.baseline?.data_origin || text.notReported}</Fact>
      </FactList>
    </div>
  );
}

export function PointReading({ pixel, text }) {
  const f = (value, unit, digits) => figure(value, unit, digits, text.notReported);
  if (!pixel) return <p className="text-ui text-fg-secondary">{text.pixelHint}</p>;
  return (
    <div role="status" data-pixel-state={pixel.state} className="space-y-2 text-ui text-fg-secondary">
      <p className="tabular-nums">{pixel.lat}, {pixel.lng}</p>
      {pixel.state === 'loading' && <p>{text.pixelLoading}</p>}
      {pixel.state === 'none' && <p>{text.pixelNone} {pixel.reason ? text.states[pixel.reason] : ''}</p>}
      {pixel.state === 'ready' && (
        <>
          <p className="text-fg-primary">{pixel.data.eo_pixel_verified ? text.pixelsUsed : text.pixelsNotUsed}</p>
          <Figures text={text} caption={text.pixel} rows={[
            { key: 'ndvi', value: f(pixel.data.ndvi, '', 3) },
            { key: 'evi', value: f(pixel.data.evi, '', 3) },
            { key: 'ndwi', value: f(pixel.data.ndwi, '', 3) },
            { key: 'carbon', value: f(pixel.data.estimated_carbon_tc_ha, 'tC/ha', 1), range: null },
          ]} />
        </>
      )}
    </div>
  );
}

/** The request for one place. `ready` is false until the place has three corners. */
export function AnalysisRequest({ text, lang, connected, ready, analysis, layer, onLayer, onSubmit }) {
  const [form, setForm] = useState({ name: '', start: '2026-01-01', end: '2026-06-01' });
  const running = analysis.state === 'running';
  const problem = text.states[analysis.state];
  return (
    <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); onSubmit({ ...form, layer }); }}>
      <Input label={text.areaName} maxLength={120} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
      <DateRangePicker required startLabel={text.from} endLabel={text.to} start={form.start} end={form.end} onChange={(range) => setForm({ ...form, ...range })} />
      <Combobox label={text.layer} value={layer} onChange={(e) => onLayer(e.target.value)} options={Object.values(LAYER_CONFIG).map((l) => [l.id, l.label[lang]])} />
      <Button type="submit" variant="primary" loading={running} disabled={!connected || running || !ready}>{running ? text.running : text.run}</Button>
      {connected && !ready && <p className="text-ui text-fg-secondary">{text.needArea}</p>}
      {problem && <p role="alert" data-testid="analysis-status" className="text-ui font-medium text-status-danger">{problem} {text.failed}</p>}
    </form>
  );
}

/** The colours of the cells on the map, with the origin of the numbers. Shown only while there are cells. */
export function Legend({ text, lang, layer, cells, job }) {
  const { label, steps } = LAYER_CONFIG[layer];
  return (
    <div data-map-legend className="space-y-2 border-t border-border-subtle py-3 text-ui">
      <p className="flex flex-wrap items-center gap-x-4 gap-y-1 font-semibold text-fg-primary">{label[lang]}
        <StatusChip tone={job.eo_pixel_verified ? 'info' : 'waiting'}>{job.eo_pixel_verified ? text.observed : text.simulated}</StatusChip></p>
      <ul className="flex flex-wrap gap-x-5 gap-y-1 text-fg-secondary">
        {steps.map((step, i) => (
          <li key={step.color} className="flex items-center gap-2 tabular-nums"><span aria-hidden="true" className="h-3.5 w-5 rounded-sm border border-border-strong" style={{ background: step.color }} />
            {step.from === null ? text.legendBelow.replace('{value}', String(steps[1].from)) : i === steps.length - 1 ? text.legendFrom.replace('{value}', String(step.from)) : `${step.from} – ${steps[i + 1].from}`}</li>
        ))}
      </ul>
      {cells.missing > 0 && <p data-cells-missing={cells.missing} className="text-fg-primary">{text.cellsMissing.replace('{missing}', String(cells.missing)).replace('{total}', String(cells.total))}</p>}
    </div>
  );
}
