'use client';

import React, { Suspense, lazy, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { PageHeader } from '../../components/ui/PageHeader';
import { Tabs } from '../../components/ui/Tabs';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/FormControls';
import { ATLAS_TEXT } from '../../features/carbon-monitoring/atlasText';
import { CHT_RESERVE, SUNDARBANS_RESERVE, calculateGeodesicMetrics } from '../../features/carbon-monitoring/constants/geoUtils';
import { LAYER_CONFIG } from '../../features/carbon-monitoring/constants/layerConfig';
import { useAtlas } from '../../features/carbon-monitoring/useAtlas';

const DmrvMapStudio = lazy(() => import('../../components/DmrvMapStudio'));

const CARD = 'rounded-lg border border-border-subtle bg-bg-surface p-4';
const isNumber = (v) => typeof v === 'number' && Number.isFinite(v);

/** A figure with its unit, or the words for a missing one. Never a zero or a sample standing in. */
const figure = (value, unit, digits, lang, missing) =>
  isNumber(value) ? `${value.toLocaleString(lang === 'bn' ? 'bn-BD' : 'en-GB', { maximumFractionDigits: digits })}${unit ? ` ${unit}` : ''}` : missing;

function ResultTable({ rows, text, caption }) {
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={caption}>
      <table className="w-full min-w-[34rem] text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-border-strong text-fg-secondary">
            {Object.entries(text.columns).map(([key, label]) => <th key={key} scope="col" className="py-2 pr-4 font-semibold">{label}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map(({ key, value, range }) => (
            <tr key={key} className="border-b border-border-subtle align-top">
              <th scope="row" className="py-3 pr-4 font-medium text-fg-primary">{text.figures[key][0]}</th>
              <td className="py-3 pr-4 font-semibold tabular-nums text-fg-primary">{value}</td>
              <td className="py-3 pr-4 tabular-nums text-fg-secondary">{range ?? text.notReported}</td>
              <td className="py-3 text-fg-secondary">{text.figures[key][1]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function JobResult({ job, text, lang }) {
  const r = job.result ?? {};
  const f = (value, unit, digits) => figure(value, unit, digits, lang, text.notReported);
  const range = (low, high, unit) => (isNumber(low) && isNumber(high) ? `${f(low, '', 1)} – ${f(high, unit, 1)}` : null);
  const facts = [
    [text.period, job.start_date && job.end_date ? `${job.start_date} – ${job.end_date}` : null],
    [text.source, job.data_source],
    [text.model, [job.provenance?.model_type, job.provenance?.model_version].filter(Boolean).join(' ')],
    [text.trainedOn, job.provenance?.model_trained_on],
    [text.baselineOrigin, job.baseline?.data_origin],
  ];
  return (
    <section data-atlas-result={job.id} className="space-y-4">
      <p role="note" className={`border-l-4 pl-3 text-sm text-fg-primary ${job.eo_pixel_verified ? 'border-accent' : 'border-status-warning'}`}>
        {job.eo_pixel_verified ? text.pixelsUsed : text.pixelsNotUsed}
      </p>
      <ResultTable text={text} caption={text.tabs.result} rows={[
        { key: 'area', value: f(r.forest_area_ha, text.hectares, 1) },
        { key: 'ndvi', value: f(r.avg_ndvi, '', 3) },
        { key: 'biomass', value: f(r.estimated_biomass, 'Mg/ha', 1), range: range(r.biomass_lower_90, r.biomass_upper_90, 'Mg/ha') },
        { key: 'carbon', value: f(r.estimated_carbon, 'tC/ha', 1), range: range(r.carbon_lower_90, r.carbon_upper_90, 'tC/ha') },
        { key: 'co2', value: f(r.tonnes_co2e, 'tCO₂e', 0) },
        { key: 'baseline', value: f(job.baseline?.counterfactual_carbon_tc_ha, 'tC/ha', 1) },
      ]} />
      <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
        {facts.map(([label, value]) => (
          <div key={label} className="flex gap-2"><dt className="text-fg-secondary">{label}:</dt><dd className="min-w-0 break-words font-medium text-fg-primary">{value || text.notReported}</dd></div>
        ))}
      </dl>
    </section>
  );
}

function PixelReading({ pixel, connected, text, lang }) {
  const f = (value, unit, digits) => figure(value, unit, digits, lang, text.notReported);
  if (!pixel) return <p className="mt-2 text-sm text-fg-secondary">{connected ? text.pixelHint : text.failed}</p>;
  return (
    <div role="status" data-pixel-state={pixel.state} className="mt-2 text-sm text-fg-secondary">
      <p className="tabular-nums">{pixel.lat}, {pixel.lng}</p>
      {pixel.state === 'loading' && <p>{text.pixelLoading}</p>}
      {pixel.state === 'none' && <p>{text.pixelNone} {pixel.reason ? text.states[pixel.reason] : ''}</p>}
      {pixel.state === 'ready' && (
        <>
          <p className="my-2 text-fg-primary">{pixel.data.eo_pixel_verified ? text.pixelsUsed : text.pixelsNotUsed}</p>
          <ResultTable text={text} caption={text.pixel} rows={[
            { key: 'ndvi', value: f(pixel.data.ndvi, '', 3) },
            { key: 'evi', value: f(pixel.data.evi, '', 3) },
            { key: 'ndwi', value: f(pixel.data.ndwi, '', 3) },
            { key: 'carbon', value: f(pixel.data.estimated_carbon_tc_ha, 'tC/ha', 1) },
          ]} />
        </>
      )}
    </div>
  );
}

/** /carbon-monitoring: draw an area, request an analysis, read what the server returned. No crediting figures exist here. */
export default function CarbonMonitoring() {
  const { i18n } = useTranslation();
  const lang = i18n.language?.startsWith('bn') ? 'bn' : 'en';
  const text = ATLAS_TEXT[lang];
  const atlas = useAtlas();
  const [tab, setTab] = useState('map');
  const [drawing, setDrawing] = useState(false);
  const [basemap, setBasemap] = useState('satellite');
  const [form, setForm] = useState({ name: '', start: '2026-01-01', end: '2026-06-01', layer: 'ndvi' });
  const set = (key) => (e) => setForm((prev) => ({ ...prev, [key]: e.target.value }));

  const { connection, points, analysis, job } = atlas;
  const connected = connection === 'connected';
  const area = points.length >= 3 ? calculateGeodesicMetrics(points).areaHa : 0;
  const running = analysis.state === 'running';
  const problem = text.states[analysis.state];
  const openAlerts = atlas.alerts.filter((a) => !a.is_resolved).length;

  const submit = async (e) => {
    e.preventDefault();
    setDrawing(false);
    if (await atlas.analyse({ ...form, name: form.name.trim() || text.area })) setTab('result');
  };

  return (
    <div className="mx-auto flex w-full max-w-[1780px] flex-col gap-4">
      <PageHeader title={text.title} description={text.description} />
      <p role="status" data-atlas-connection={connection} className="text-sm font-medium text-fg-primary">{text.connection[connection]}</p>
      <Tabs activeTab={tab} onChange={setTab} tabs={[
        { id: 'map', label: text.tabs.map },
        { id: 'result', label: text.tabs.result },
        { id: 'alerts', label: openAlerts ? `${text.tabs.alerts} (${openAlerts})` : text.tabs.alerts },
      ]} />

      {tab === 'map' && (
        <div className="grid gap-4 lg:grid-cols-[20rem_minmax(0,1fr)]">
          <form onSubmit={submit} className={`${CARD} flex flex-col gap-4`}>
            <fieldset className="flex flex-col gap-2">
              <legend className="text-sm font-semibold text-fg-primary">{text.area}</legend>
              <p className="text-sm text-fg-secondary">{area > 0 ? figure(area, text.hectares, 0, lang, '') : text.noArea}</p>
              <Button type="button" variant="secondary" size="sm" aria-pressed={drawing} onClick={() => { if (!drawing) atlas.setPoints([]); setDrawing(!drawing); }}>{drawing ? text.stopDrawing : text.draw}</Button>
              <Button type="button" variant="secondary" size="sm" onClick={() => atlas.showOutline(SUNDARBANS_RESERVE)}>{text.trySundarbans}</Button>
              <Button type="button" variant="secondary" size="sm" onClick={() => atlas.showOutline(CHT_RESERVE)}>{text.tryHills}</Button>
              {points.length > 0 && <Button type="button" variant="secondary" size="sm" onClick={() => atlas.setPoints([])}>{text.clear}</Button>}
              <p className="text-xs text-fg-secondary">{text.outlineNote}</p>
              <label className="text-xs font-semibold text-fg-primary">{text.upload}
                <input type="file" accept=".geojson,.json,.kml" disabled={!connected} className="mt-1 block min-h-[44px] w-full text-sm text-fg-secondary focus-ring-standard"
                  onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ''; if (file) atlas.uploadBoundary(file); }} />
              </label>
            </fieldset>
            <label className="text-xs font-semibold text-fg-primary">{text.areaName}<Input className="mt-1" maxLength={120} value={form.name} onChange={set('name')} /></label>
            <div className="grid grid-cols-2 gap-3">
              <label className="text-xs font-semibold text-fg-primary">{text.from}<Input className="mt-1 !px-2" type="date" required max={form.end} value={form.start} onChange={set('start')} /></label>
              <label className="text-xs font-semibold text-fg-primary">{text.to}<Input className="mt-1 !px-2" type="date" required min={form.start} value={form.end} onChange={set('end')} /></label>
            </div>
            <Select label={text.layer} value={form.layer} onChange={set('layer')} options={Object.values(LAYER_CONFIG).map((l) => ({ value: l.id, label: l.label[lang] }))} />
            <Button type="submit" variant="primary" loading={running} disabled={!connected || running || !(area > 0)}>{running ? text.running : text.run}</Button>
            {connected && !(area > 0) && <p className="text-xs text-fg-secondary">{text.needArea}</p>}
            {problem && <p role="alert" data-testid="analysis-status" className="text-sm font-medium text-status-danger">{problem} {text.failed}</p>}
          </form>
          <div className="flex min-w-0 flex-col gap-4">
            <Suspense fallback={<div className="h-[560px] rounded-lg bg-bg-surface" />}>
              <DmrvMapStudio drawPoints={points} setDrawPoints={atlas.setPoints} isDrawing={drawing} basemap={basemap} setBasemap={setBasemap}
                activeLayer={form.layer} layerConfig={LAYER_CONFIG} inspectedPixel={atlas.pixel} activeAlerts={atlas.alerts} selectedJob={job}
                mapBounds={atlas.bounds} onPixelClick={atlas.inspect} onFinishDrawing={() => setDrawing(false)} analyzing={running}
                text={{ ...text.map3d, legend: LAYER_CONFIG[form.layer].label[lang] }} />
            </Suspense>
            <section className={CARD}>
              <h2 className="text-sm font-semibold text-fg-primary">{text.pixel}</h2>
              <PixelReading pixel={atlas.pixel} connected={connected} text={text} lang={lang} />
            </section>
          </div>
        </div>
      )}

      {tab === 'result' && (
        <div className={`${CARD} space-y-6`}>
          {job ? <JobResult job={job} text={text} lang={lang} /> : <p className="text-sm text-fg-secondary">{text.noHistory}</p>}
          {atlas.history.length > 1 && (
            <Select label={text.history} value={job?.id} onChange={(e) => atlas.showJob(atlas.history.find((j) => j.id === e.target.value))}
              options={atlas.history.map((j) => ({ value: j.id, label: `${j.project_name || text.area} · ${j.start_date ?? ''} – ${j.end_date ?? ''}` }))} />
          )}
        </div>
      )}

      {tab === 'alerts' && (
        <div className={`${CARD} space-y-3`}>
          <p className="text-sm text-fg-secondary">{text.alertsNote}</p>
          {atlas.alerts.length === 0 && <p className="text-sm text-fg-primary">{text.alertsNone}</p>}
          <ul className="divide-y divide-border-subtle">
            {atlas.alerts.map((a) => (
              <li key={a.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                <div className="min-w-0"><p className="font-medium text-fg-primary">{a.message}</p><p className="text-fg-secondary">{a.suggested_action}</p></div>
                {a.is_resolved ? <span className="text-fg-secondary">{text.resolved}</span> : <Button variant="secondary" size="sm" onClick={() => atlas.resolveAlert(a.id)}>{text.resolve}</Button>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
