'use client';

// One observation from the ground, in the words of the person who was there. It is kept on the device first. What was not
// measured stays empty and is sent as missing.
import { useState } from 'react';
import { Button, Input, Notice, Select } from '../ui';
import { Lines, devicePosition } from './SiteForm';
import { cleanPhoto, keepDraft, sendDraft } from './drafts';
import { readingsFrom, treesFrom } from './observatoryModel';
import { useObservatoryTexts } from './texts';

// [name, kind]: n number, i whole number, t text, d day, b yes or no, or a list of choices; the group is where it goes in the record
const FIELDS = {
  VISIT: [], LAND_DOCUMENT: [['about', ['LAND_RIGHTS', 'ADDITIONALITY', 'LEAKAGE', 'PERMANENCE']]], LAND_COVER_POINT: [['land_cover', 'cover']],
  TREE_PLOT: [['protocol', 't'], ['stratum', 't'], ['equation', 'equation'], ['area_ha', 'n'], ['min_dbh', 'n']],
  WATER_LEVEL: [['start', 'd', 'season'], ['end', 'd', 'season'], ['established', 'd', 'season'], ['method', ['TRANSPLANTED', 'DIRECT_SEEDED'], 'season'], ['irrigation_controlled', 'b', 'season'], ['nitrogen_kg_ha', 'n', 'season'], ['organic_input_t_ha', 'n', 'season'], ['yield_t_ha', 'n', 'season'], ['straw', 't', 'season'], ['baseline_practice', 't', 'season'], ['soil_carbon_checked', 'b', 'season']],
  COAST: [['species', 't'], ['planted', 'i'], ['survivors', 'i'], ['counted_of', 'i'], ['salinity_ppt', 'n'], ['tide', ['LOW', 'RISING', 'HIGH', 'FALLING']], ['soil_cores', 'i'], ['hydrology', 't'], ['sea_level_assessed', 'b']],
  BIOCHAR_BATCH: [['feedstock_type', 't'], ['feedstock_is_waste', 'b'], ['feedstock_wet_kg', 'n'], ['moisture_pct', 'n'], ['pyrolysis_method', 't'], ['temperature_c', 'n'], ['gases_burned', 'b'], ['energy_input_kwh', 'n'], ['biochar_dry_kg', 'n'], ['organic_carbon_pct', 'n'], ['h_to_corg', 'n'], ['laboratory', 't'], ['transport_km', 'n'], ['produced_on', 'd'], ['applied_kg', 'n'], ['applied_on', 'd'], ['applied_where', 't'], ['lifecycle_boundary', 't']].map(([n, k]) => [n, k, 'batch']),
};
const NEEDS_PLACE = ['TREE_PLOT', 'LAND_COVER_POINT'];
const REQUIRED = { TREE_PLOT: ['protocol', 'equation', 'area_ha', 'trees'], LAND_COVER_POINT: ['land_cover'], LAND_DOCUMENT: ['about'], WATER_LEVEL: [], COAST: [], BIOCHAR_BATCH: [], VISIT: [] };
const today = () => new Date().toISOString().slice(0, 10);

/** The record as the service wants it, or the names of what is missing or cannot be read. */
export function recordFrom(type, v) {
  const missing = [...(v.surveyor?.trim() ? [] : ['surveyor']), ...REQUIRED[type].filter((k) => !String(v[k] ?? '').trim())];
  const value = (kind, x) => (x === undefined || x === '' ? null : kind === 'b' ? x === 'yes' : ['n', 'i'].includes(kind) ? Number(x) : x);
  const record = { type, observed_on: v.observed_on, surveyor: v.surveyor?.trim(), note: v.note?.trim() || null, documents: [], position: null };
  if (v.lat || v.lon) {
    const [lat, lon] = [Number(v.lat), Number(v.lon)];
    if (!v.lat || !v.lon || !Number.isFinite(lat) || !Number.isFinite(lon)) missing.push('position'); else record.position = [lon, lat];
  } else if (NEEDS_PLACE.includes(type)) missing.push('position');
  for (const [name, kind, group] of FIELDS[type]) {
    const x = value(kind, v[name]);
    if (group) record[group] = { ...record[group], [name]: x }; else if (!['area_ha', 'min_dbh'].includes(name)) record[name] = x;
  }
  if (type === 'TREE_PLOT') {
    record.design = [{ min_dbh: Number(v.min_dbh || 0), max_dbh: null, area_ha: Number(v.area_ha) }];
    record.trees = treesFrom(v.trees || '');
    if (v.trees && !record.trees) missing.push('trees');
  }
  if (type === 'WATER_LEVEL') {
    record.readings = readingsFrom(v.readings || '');
    if (!record.readings) missing.push('readings');
  }
  return missing.length ? { missing: [...new Set(missing)] } : { record };
}

export default function FieldForm({ site, overview, owner, onKept, onSent }) {
  const { G } = useObservatoryTexts();
  const [type, setType] = useState('VISIT');
  const [v, setV] = useState({ observed_on: today() });
  const [photos, setPhotos] = useState([]);
  const [state, setState] = useState({});
  const set = (k) => (e) => { const { value } = e.target; setV((o) => ({ ...o, [k]: value })); };
  const nameOf = (k) => (['surveyor', 'position'].includes(k) ? G(`field.${k}`) : G(`f.${k}`));
  const addPhoto = async (e) => {
    const [file] = e.target.files || [];
    e.target.value = '';
    if (!file) return;
    try { const photo = await cleanPhoto(file); setPhotos((p) => [...p, photo].slice(0, 6)); setState({}); } catch { setState({ error: 'photo' }); }
  };
  const here = async () => { const at = await devicePosition(); if (at) setV((o) => ({ ...o, lat: at[0].toFixed(6), lon: at[1].toFixed(6) })); else setState({ error: 'position' }); };
  const save = async (e) => {
    e.preventDefault();
    const { record, missing } = recordFrom(type, v);
    if (missing) { setState({ missing }); return; }
    const draft = { key: crypto.randomUUID(), owner, site: site.site_id, siteName: site.title, record, photos, savedAt: Date.now() };
    try {
      await keepDraft(draft);
      onKept();
    } catch { // no database in this browser: nothing can wait, so it is sent now or stays in the form
      setState({ noStore: true });
      try { await sendDraft(draft); onSent(); } catch { return; }
    }
    setV((o) => ({ observed_on: today(), surveyor: o.surveyor }));
    setPhotos([]);
  };
  const input = ([name, kind]) => {
    const common = { key: `${type}-${name}`, label: G(`f.${name}`), value: v[name] ?? '', onChange: set(name) };
    const choice = (options) => <Select {...common} key={common.key} options={[['', G('f.unknown')], ...options]} />;
    if (Array.isArray(kind)) return choice(kind.map((o) => [o, G(`f.${o}`)]));
    if (kind === 'b') return choice([['yes', G('f.yes')], ['no', G('f.no')]]);
    if (kind === 'cover') return choice(overview.legends.land_cover.items.map((i) => [i.code, G(`cover.${i.code}`)]));
    if (kind === 'equation') return choice(Object.entries(overview.methods.equations).map(([id, q]) => [id, q.name]));
    return <Input {...common} key={common.key} type={{ d: 'date', t: 'text' }[kind] || 'number'} step={{ n: 'any', i: 1 }[kind]} maxLength={kind === 't' ? 200 : undefined} />;
  };
  return (
    <form onSubmit={save} className="space-y-4" aria-label={G('field.title')} data-field-form noValidate>
      <div className="grid gap-4 sm:grid-cols-3">
        <Select label={G('field.type')} value={type} onChange={(e) => { setType(e.target.value); setState({}); }} options={overview.field_types.map((x) => [x, G(`type.${x}`)])} />
        <Input type="date" label={G('field.date')} value={v.observed_on} max={today()} onChange={set('observed_on')} required />
        <Input label={G('field.surveyor')} hint={G('field.surveyorHint')} value={v.surveyor ?? ''} onChange={set('surveyor')} maxLength={80} />
      </div>
      {FIELDS[type].length > 0 && <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{FIELDS[type].map(input)}</div>}
      {type === 'TREE_PLOT' && <Lines label={G('f.trees')} hint={G('f.treesHint')} value={v.trees ?? ''} onChange={set('trees')} />}
      {type === 'WATER_LEVEL' && <Lines label={G('f.readings')} hint={G('f.readingsHint')} value={v.readings ?? ''} onChange={set('readings')} />}
      <fieldset className="grid items-end gap-4 sm:grid-cols-3"><legend className="mb-2 text-ui font-semibold text-fg-primary">{G('field.position')}</legend>
        <Input label={G('field.lat')} inputMode="decimal" value={v.lat ?? ''} onChange={set('lat')} /><Input label={G('field.lon')} inputMode="decimal" value={v.lon ?? ''} onChange={set('lon')} />
        <Button onClick={here}>{G('form.here')}</Button></fieldset>
      <Lines label={G('field.remark')} rows={2} maxLength={2000} value={v.note ?? ''} onChange={set('note')} />
      <div className="max-w-xl space-y-1"><Input type="file" accept="image/*" label={G('field.photos')} hint={G('field.photosHint')} disabled={photos.length >= 6} onChange={addPhoto} />
        {photos.length > 0 && <p className="text-ui text-fg-secondary" data-photo-count={photos.length}>{G('field.photoCount', { count: photos.length })} <Button size="sm" variant="ghost" onClick={() => setPhotos([])}>{G('form.clear')}</Button></p>}</div>
      <Notice error={state.missing ? G('field.missing', { what: state.missing.map(nameOf).join(', ') }) : state.noStore ? G('field.noStore') : state.error === 'position' ? G('form.noPosition') : state.error ? G('field.missing', { what: G('field.photos') }) : null} />
      <Button type="submit" variant="primary">{G('field.save')}</Button>
    </form>);
}
