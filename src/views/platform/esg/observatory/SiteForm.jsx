'use client';

// Registering one piece of land: its outline from the map, a file, typed corners or the device's position, and the consent of
// the person who holds it. The service checks the outline and works out its area.
import { useRef, useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Panel, Select, useAction } from '../ui';
import { AtlasMap } from './AtlasMap';
import { boundsOf, cornersFrom, outlineFrom, ring } from './observatoryModel';
import { GEO, hectares, useObservatoryTexts } from './texts';

const control = 'w-full rounded-control border border-border-strong bg-bg-surface p-3 font-mono text-ui text-fg-primary';
export function Lines({ label, hint, error, ...props }) {
  return <label className="block space-y-1 text-caption font-medium text-fg-secondary">{label}<textarea rows={4} className={control} aria-invalid={Boolean(error)} {...props} />{hint && <span className="block font-normal text-fg-muted">{hint}</span>}{error && <span role="alert" className="block text-status-danger">{error}</span>}</label>;
}

/** The place the device reports, once, after the person asked for it. */
export const devicePosition = () => new Promise((resolve) => {
  if (!navigator.geolocation) { resolve(null); return; }
  navigator.geolocation.getCurrentPosition((p) => resolve([p.coords.latitude, p.coords.longitude]), () => resolve(null), { enableHighAccuracy: true, timeout: 20_000 });
});

export default function SiteForm({ overview, onDone, onCancel }) {
  const { G } = useObservatoryTexts();
  const action = useAction();
  const map = useRef(null);
  const [corners, setCorners] = useState([]);
  const [file, setFile] = useState(null);
  const [typed, setTyped] = useState('');
  const [problem, setProblem] = useState(null);
  const [bounds, setBounds] = useState(null);
  const [land, setLand] = useState('FOREST');
  const add = (lat, lon) => { setFile(null); setProblem(null); setCorners((c) => [...c, [lat, lon]]); };
  const here = async () => {
    const at = await devicePosition();
    if (!at) { setProblem(G('form.noPosition')); return; }
    add(...at);
    setBounds([[at[0] - 0.002, at[1] - 0.002], [at[0] + 0.002, at[1] + 0.002]]);
  };
  const readFile = async (e) => {
    const chosen = e.target.files?.[0];
    if (!chosen) return;
    const outline = chosen.size > 2_000_000 ? null : await chosen.text().then((text) => outlineFrom(JSON.parse(text))).catch(() => null);
    setProblem(outline ? null : G('form.fileBad'));
    setFile(outline);
    if (outline) { setCorners([]); if (!outline.crs) setBounds(boundsOf(outline.geometry)); }
  };
  const useTyped = () => { const c = cornersFrom(typed); setProblem(c ? null : G('form.typedHint')); if (c) { setFile(null); setCorners(c); if (c.length > 2) setBounds(boundsOf(ring(c))); } };
  const submit = async (e) => {
    e.preventDefault();
    if (!file && corners.length < 3) { setProblem(G('form.needOutline')); return; }
    const f = Object.fromEntries(new FormData(e.currentTarget));
    const body = { name: f.name, ecosystem: land, methodology: f.methodology || null, holder: f.holder || null, purpose: f.purpose || null, consent: f.consent === 'on', geometry: file?.geometry || ring(corners), crs: file?.crs || null };
    const saved = await action.run(() => esgSend('POST', `${GEO}/sites`, body), G('form.saved'));
    if (saved) onDone(saved.site_id);
  };
  const methods = Object.entries(overview.methods.methodologies).filter(([, m]) => m.land.includes(land));
  return (
    <Panel title={G('form.siteTitle')} description={G('form.siteNote')} actions={onCancel && <Button variant="ghost" onClick={onCancel}>{G('view.atlas')}</Button>}>
      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_22rem]" data-site-form>
        <div className="min-w-0 space-y-3">
          <AtlasMap geometry={file && !file.crs ? file.geometry : corners.length > 2 ? ring(corners) : null} drawing={corners} name={G('form.outline')} mapRef={map} onPick={add} bounds={bounds} canAsk={overview.live} outside={overview.live} />
          <p className="text-ui text-fg-secondary">{G('form.draw')} <strong className="text-fg-primary">{G('form.corners', { count: file ? boundsCount(file.geometry) : corners.length })}</strong></p>
          <div className="flex flex-wrap gap-2">
            <Button size="sm" onClick={() => { const c = map.current?.getCenter(); if (c) add(c.lat, c.lng); }}>{G('form.addMiddle')}</Button>
            <Button size="sm" onClick={here}>{G('form.here')}</Button>
            <Button size="sm" variant="ghost" disabled={!corners.length} onClick={() => setCorners((c) => c.slice(0, -1))}>{G('form.undo')}</Button>
            <Button size="sm" variant="ghost" disabled={!corners.length && !file} onClick={() => { setCorners([]); setFile(null); }}>{G('form.clear')}</Button>
          </div>
          <Notice error={problem} />
        </div>
        <form onSubmit={submit} className="space-y-4" aria-label={G('form.siteTitle')}>
          <Input label={G('form.name')} name="name" required maxLength={200} />
          <Select label={G('form.use')} name="ecosystem" value={land} onChange={(e) => setLand(e.target.value)} options={overview.ecosystems.map((x) => [x, G(`ecosystem.${x}`)])} />
          <Select label={G('form.method')} name="methodology" key={land} options={[['', G('form.noMethod')], ...methods.map(([id, m]) => [id, `${m.name} ${m.version} (${G(`methods.status.${m.status}`)})`])]} />
          <Input type="file" label={G('form.file')} accept=".json,.geojson,application/geo+json" onChange={readFile} />
          <details className="text-ui"><summary className="cursor-pointer py-2 font-medium text-fg-primary">{G('form.typed')}</summary>
            <div className="space-y-2"><Lines label={G('form.typed')} hint={G('form.typedHint')} value={typed} onChange={(e) => setTyped(e.target.value)} /><Button size="sm" onClick={useTyped}>{G('form.apply')}</Button></div></details>
          <Input label={G('form.holder')} name="holder" maxLength={200} hint={G('form.holderHint')} />
          <Input label={G('form.purpose')} name="purpose" maxLength={2000} />
          <label className="flex items-start gap-3 text-ui text-fg-primary"><input type="checkbox" name="consent" className="mt-0.5 h-5 w-5 shrink-0 accent-accent" />{G('form.consent')}</label>
          <Notice error={action.error} />
          <Button type="submit" variant="primary" loading={action.busy}>{G('form.save')}</Button>
        </form>
      </div>
    </Panel>);
}
const boundsCount = (geometry) => Math.max(0, geometry.coordinates.flat(geometry.type === 'Polygon' ? 1 : 2).length - 1);

export function Overlaps({ site }) {
  const { G } = useObservatoryTexts();
  return (site.content.conflicts || []).map((c) => <p key={c.key} className="border-l-2 border-status-warning pl-3 text-ui text-fg-secondary">{G('form.overlap', { ha: hectares(c.ha) })}</p>);
}
