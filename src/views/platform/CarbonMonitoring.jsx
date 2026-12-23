'use client';

// /carbon-monitoring: choose or draw a place, ask the analysis server about it, read what it returned. Every figure on
// this page comes from that answer; without one the page says why. No crediting figure exists here.
import React, { useMemo, useRef, useState } from 'react';
import dynamic from 'next/dynamic';
import { useTranslation } from 'react-i18next';
import { useTheme } from '../../context/ThemeContext';
import { Button } from '../../components/ui/Button';
import { Fact, FactList } from '../../components/ui/EvidenceDrawer';
import { Input } from '../../components/ui/Fields';
import { PageHeader } from '../../components/ui/PageHeader';
import { StatusChip } from '../../components/ui/StatusChip';
import { Tabs } from '../../components/ui/Tabs';
import { ATLAS_TEXT } from '../../features/carbon-monitoring/atlasText';
import reference from '../../features/carbon-monitoring/bangladesh.json';
import { CHT_RESERVE, SUNDARBANS_RESERVE, calculateGeodesicMetrics } from '../../features/carbon-monitoring/constants/geoUtils';
import { alertShapes, atlasLayers, drawingShape, placeShape, pointShape, resultCells } from '../../features/carbon-monitoring/mapShapes';
import { AnalysisRequest, JobResult, Legend, PointReading, Section, figure } from '../../features/carbon-monitoring/PlacePanel';
import { useAtlas } from '../../features/carbon-monitoring/useAtlas';

const MAP_SIZE = 'h-[max(20rem,48dvh)] lg:h-[max(30rem,calc(100dvh-17rem))]';
const MapCanvas = dynamic(() => import('../../components/ui/MapCanvas').then((m) => m.MapCanvas), { ssr: false, loading: () => <div className={`bg-bg-muted ${MAP_SIZE}`} /> });

const OUTLINES = { sundarbans: SUNDARBANS_RESERVE, hills: CHT_RESERVE };
const CONNECTION_TONE = { connected: 'success', connecting: 'waiting', offline: 'neutral', signIn: 'info' };

function PlaceRow({ active, name, note, onClick, ...rest }) {
  return (
    <li className="border-b border-border-subtle">
      <Button variant="ghost" aria-pressed={active} onClick={onClick} {...rest}
        className={`!h-auto w-full !justify-start border-l-2 !px-3 py-2 text-left ${active ? 'border-accent bg-bg-elevated !text-fg-primary' : 'border-transparent'}`}>
        <span className="block"><span className="block font-semibold text-fg-primary">{name}</span><span className="block text-caption text-fg-secondary">{note}</span></span>
      </Button>
    </li>
  );
}

export default function CarbonMonitoring() {
  const { i18n } = useTranslation();
  const { theme } = useTheme();
  const lang = i18n.language?.startsWith('bn') ? 'bn' : 'en';
  const text = ATLAS_TEXT[lang];
  const atlas = useAtlas();
  const { connection, points, analysis, job, pixel, alerts, history } = atlas;
  const map = useRef(null);
  const [place, setPlace] = useState(null); // an outline, 'own' or the id of a job; null follows the latest job
  const [drawing, setDrawing] = useState(false);
  const [background, setBackground] = useState('satellite');
  const [pictures, setPictures] = useState('shown');
  const [layer, setLayer] = useState('ndvi');

  const connected = connection === 'connected';
  const chosen = place ?? job?.id ?? null;
  const area = points.length >= 3 ? calculateGeodesicMetrics(points).areaHa : 0;
  const openAlerts = alerts.filter((a) => !a.is_resolved);
  const cells = useMemo(() => resultCells(points, layer, job), [points, layer, job]);
  const layers = useMemo(() => atlasLayers(), []);
  const data = useMemo(() => ({
    reference, cells: cells.shapes, place: placeShape(points), drawing: drawingShape(points, drawing), alerts: alertShapes(alerts), point: pointShape(pixel),
  }), [cells, points, drawing, alerts, pixel]);

  const middle = () => { const { lat, lng } = map.current.getCenter(); return [lat, lng]; };
  const addCorner = (corner) => atlas.setPoints((all) => [...all, corner]);
  // On a narrow screen the list is below the map, so the page goes back to the map that shows the choice.
  const open = (id) => { setPlace(id); if (window.matchMedia('(max-width: 1023px)').matches) map.current?.getContainer().scrollIntoView({ block: 'center' }); };
  const choose = (id, ring) => { open(id); setDrawing(false); atlas.showOutline(ring); };
  const showJob = (next) => { open(next.id); setDrawing(false); setLayer((now) => next.analysis_type ?? now); atlas.showJob(next); };
  const draw = () => { open('own'); atlas.clearPlace(); setDrawing(true); };
  const submit = async (form) => {
    setDrawing(false);
    const done = await atlas.analyse({ ...form, name: form.name.trim() || text.outlines[chosen] || text.unnamed });
    if (done) setPlace(done.id);
  };

  const name = text.outlines[chosen] || (chosen === 'own' ? text.own : job?.project_name || text.unnamed);
  const kind = OUTLINES[chosen] ? 'outline' : chosen === 'own' ? 'own' : 'job';

  return (
    <div>
      <PageHeader title={text.title} description={text.description} />
      {/* On a line of its own: its text is known only after a moment and must not push the title. */}
      <p className="mb-5"><StatusChip role="status" data-atlas-connection={connection} tone={CONNECTION_TONE[connection]} className="!whitespace-normal">{text.connection[connection]}</StatusChip></p>
      <div className="grid gap-x-8 gap-y-6 lg:grid-cols-[minmax(0,1fr)_21rem] 3xl:grid-cols-[minmax(0,1fr)_28rem]">
        <div className="min-w-0">
          <MapCanvas className={`rounded-surface ${MAP_SIZE}`} mapRef={map} label={text.map} unsupported={text.unsupported} background={background === 'plain' ? theme : background}
            data={data} layers={layers} bounds={atlas.bounds} crosshair={drawing} onPictures={setPictures}
            onPick={(lat, lng) => (drawing ? addCorner([lat, lng]) : atlas.inspect(lat, lng))}
            onDoublePick={() => { if (!drawing || points.length < 3) return false; setDrawing(false); return true; }} />
          {cells.total > 0 && <Legend text={text} lang={lang} layer={layer} cells={cells} job={job} />}
          <div className="mt-2 flex flex-wrap items-center justify-between gap-x-6 gap-y-1">
            <p data-map-pictures={pictures} className="max-w-prose text-caption text-fg-secondary">{text.pictures[pictures]} {text.reference}</p>
            <Tabs size="sm" label={text.background} activeTab={background} onChange={setBackground} tabs={Object.entries(text.backgrounds).map(([id, label]) => ({ id, label }))} />
          </div>
        </div>

        <div className="min-w-0 space-y-6">
          <section aria-label={text.places}>
            <h2 className="mb-2 text-base font-semibold text-fg-primary">{text.places}</h2>
            <ul className="border-t border-border-subtle">
              {Object.entries(OUTLINES).map(([id, ring]) => <PlaceRow key={id} data-place={id} active={chosen === id} name={text.outlines[id]} note={text.kind.outline} onClick={() => choose(id, ring)} />)}
              <PlaceRow data-place="own" active={chosen === 'own'} name={text.own} note={text.draw} onClick={draw} />
              {history.map((j) => <PlaceRow key={j.id} data-place="job" active={chosen === j.id} name={j.project_name || text.unnamed} note={`${text.kind.job}, ${j.start_date ?? ''} – ${j.end_date ?? ''}`} onClick={() => showJob(j)} />)}
            </ul>
            {connected && history.length === 0 && <p className="mt-2 text-ui text-fg-secondary">{text.noHistory}</p>}
          </section>

          {!chosen && <p className="text-ui text-fg-secondary">{text.placeHint}</p>}
          {chosen && (
            <Section title={name} data-place-details={kind}>
              <FactList>
                <Fact label={text.area}>{area > 0 ? figure(area, text.hectares, 0, '') : '—'}</Fact>
                <Fact label={text.reading}>{job ? (job.eo_pixel_verified ? text.observed : text.simulated) : text.noReading}</Fact>
                <Fact wide label={text.outline}>{text.kind[kind]}</Fact>
              </FactList>
              {chosen === 'own' && (
                <div className="mt-4 space-y-3">
                  {drawing && <p className="text-ui text-fg-secondary">{text.drawHint}</p>}
                  <div className="flex flex-wrap gap-2">
                    {drawing ? <><Button size="sm" onClick={() => addCorner(middle())}>{text.addMiddle}</Button>
                      <Button size="sm" variant="ghost" disabled={!points.length} onClick={() => atlas.setPoints((all) => all.slice(0, -1))}>{text.removeLast}</Button>
                      <Button size="sm" disabled={points.length < 3} onClick={() => setDrawing(false)}>{text.stopDrawing}</Button></>
                      : <Button size="sm" onClick={draw}>{text.draw}</Button>}
                    {points.length > 0 && <Button size="sm" variant="ghost" onClick={draw}>{text.clear}</Button>}
                  </div>
                  <details open={drawing} className="text-ui"><summary className="cursor-pointer py-1 font-medium text-fg-primary">{text.corners} ({points.length})</summary>
                    {points.length === 0 ? <p className="text-fg-secondary">{text.cornersNone}</p>
                      : <ol className="list-decimal pl-6 tabular-nums text-fg-secondary">{points.map(([lat, lng], i) => <li key={`${i}-${lat}`}>{lat.toFixed(4)}, {lng.toFixed(4)}</li>)}</ol>}</details>
                  <Input type="file" label={text.upload} accept=".geojson,.json,.kml" disabled={!connected}
                    onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ''; setDrawing(false); if (file) atlas.uploadBoundary(file); }} />
                </div>
              )}
            </Section>
          )}
          {chosen && job && <Section title={text.result}><JobResult job={job} text={text} lang={lang} /></Section>}
          {chosen && kind !== 'job' && (
            <Section title={text.request}>
              <AnalysisRequest text={text} lang={lang} connected={connected} ready={area > 0} analysis={analysis} layer={layer} onLayer={setLayer} onSubmit={submit} />
            </Section>
          )}
          {(connected || pixel) && (
            <Section title={text.pixel}>
              <PointReading pixel={pixel} text={text} />
              {connected && <Button size="sm" className="mt-3" onClick={() => atlas.inspect(...middle())}>{text.readMiddle}</Button>}
            </Section>
          )}
          {openAlerts.length > 0 && (
            <Section title={`${text.alerts} (${openAlerts.length})`}>
              <p className="text-ui text-fg-secondary">{text.alertsNote}</p>
              <ul className="divide-y divide-border-subtle">
                {openAlerts.map((a) => (
                  <li key={a.id} className="space-y-2 py-3 text-ui"><p className="font-medium text-fg-primary">{a.message}</p><p className="text-fg-secondary">{a.suggested_action}</p>
                    <Button size="sm" onClick={() => atlas.resolveAlert(a.id)}>{text.resolve}</Button></li>
                ))}
              </ul>
            </Section>
          )}
        </div>
      </div>
    </div>
  );
}
