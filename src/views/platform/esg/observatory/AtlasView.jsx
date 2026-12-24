'use client';

// One site through time: one date in a chosen layer, two dates beside each other, or what changed between them. The page
// opens with a genuine image; every figure beside it comes from the service and names its images.
import { useCallback, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { FilterBar } from '../../../../components/ui/FilterBar';
import { LoadingState } from '../../../../components/ui/States';
import { Tabs } from '../../../../components/ui/Tabs';
import { esgGet, esgSend } from '../../../../lib/esgApi';
import { Button, Failure, Loading, Notice, Panel, Select, Table, keepInAddress, useAction, useEsgData } from '../ui';
import { AtlasMap } from './AtlasMap';
import { AddImages, SceneDrawer } from './ScenePanels';
import { Hectares, KindChip, KindGuide, Legend, SeriesChart, TimeLine } from './parts';
import { firstPair, sameLine, seasonGap } from './observatoryModel';
import { GEO, twoPlaces, useObservatoryTexts } from './texts';
import { usePainted, usePicture } from './usePicture';

const MODES = ['picture', 'compare', 'change'];
const NOBODY = [];

export default function AtlasView({ site, overview, can, me, onEvidence }) {
  const { G, siteName } = useObservatoryTexts();
  const scenes = useEsgData(`${GEO}/sites/${site.site_id}/scenes`);
  if (scenes.error || !scenes.data) return <Loading state={scenes} empty=""><LoadingState rows={8} /></Loading>;
  return scenes.data.some((s) => s.source !== 'worldcover')
    ? <Atlas {...{ site, overview, can, me, onEvidence }} scenes={scenes.data} reload={scenes.reload} />
    : (
      <div className="space-y-8">
        <AtlasMap geometry={site.content.geometry} name={siteName(site)} canAsk={overview.live} outside={overview.live && site.content.visibility === 'PUBLIC_AREA'} />
        <Panel title={G('add.title')} description={G('add.note')}><AddImages site={site} overview={overview} can={can} onDone={scenes.reload} /></Panel>
      </div>);
}

function Atlas({ site, scenes, overview, can, me, reload, onEvidence }) {
  const { G, siteName, day } = useObservatoryTexts();
  const asked = useSearchParams();
  const dated = useMemo(() => scenes.filter((s) => s.source !== 'worldcover' && !s.outline_changed), [scenes]);
  const cover = scenes.find((s) => s.source === 'worldcover' && !s.outline_changed);
  const pair = useMemo(() => firstPair(scenes), [scenes]);
  const [mode, setMode] = useState(MODES.includes(asked.get('mode')) ? asked.get('mode') : 'picture');
  const [sceneId, setSceneId] = useState(pair[1] || dated.at(-1)?.id || scenes.at(-1).id);
  const [layer, setLayer] = useState('true_colour');
  const [before, setBefore] = useState(pair[0] || dated[0]?.id);
  const [after, setAfter] = useState(pair[1] || dated.at(-1)?.id);
  const [confirm, setConfirm] = useState('');
  const [index, setIndex] = useState('ndvi');
  const [split, setSplit] = useState(0.5);
  const [strength, setStrength] = useState(1);
  const [light, setLight] = useState(() => navigator.connection?.saveData === true); // somebody who saves data gets the image without the map program
  const [about, setAbout] = useState(null);
  const [place, setPlace] = useState(null);
  const map = useRef(null);
  const save = useAction();
  const byId = (id) => scenes.find((s) => s.id === id);
  const [scene, early, late] = [byId(sceneId), byId(before), byId(after)];
  const base = `${GEO}/sites/${site.site_id}`;
  const series = useEsgData(`${base}/series`);
  const field = useEsgData(`${base}/records?kind=FIELD`);

  const pictureOf = (s, name) => `${base}/layer?scene_id=${s.id}&name=${name}`;
  const isCover = mode === 'picture' && layer === 'land_cover';
  const shownScene = isCover ? cover : scene;
  // A class map has no second date, so two dates are compared in a layer both have.
  const common = layer === 'land_cover' ? 'true_colour' : layer;
  const laterOnes = dated.filter((s) => early && s.source === early.source && s.observed_on > early.observed_on);
  const comparable = mode === 'change' && early && laterOnes.some((s) => s.id === after);
  const query = `before_id=${before}&after_id=${after}&index=${index}${confirm ? `&confirm_id=${confirm}` : ''}`;
  const change = useEsgData(comparable ? `${base}/change?${query}` : null);
  const first = usePicture(mode === 'picture' ? pictureOf(shownScene, isCover ? 'land_cover' : layer) : mode === 'compare' ? early && pictureOf(early, common) : late && pictureOf(late, 'true_colour'), me);
  const second = usePicture(mode === 'compare' ? late && pictureOf(late, common) : comparable ? `${base}/change-layer?${query}` : null, me);
  const lineInFirst = mode === 'compare' && early?.corners && late?.corners ? sameLine(split, late.corners, early.corners) : 1;
  const lower = usePainted(first, 0, lineInFirst);
  const upper = usePainted(second, mode === 'compare' ? split : 0, 1);
  const cornersA = (mode === 'picture' ? shownScene : mode === 'compare' ? early : late)?.corners;
  const images = useMemo(() => [
    lower && cornersA && { id: 'a', ...lower, corners: cornersA, opacity: mode === 'picture' ? strength : 1 }, upper && lower && late?.corners && mode !== 'picture' && { id: 'b', ...upper, corners: late.corners },
  ].filter(Boolean), [lower?.canvas, lower?.stamp, upper?.canvas, upper?.stamp, cornersA, late, strength, mode]); // eslint-disable-line react-hooks/exhaustive-deps

  const point = useAction();
  const [reading, setReading] = useState(null);
  const read = useCallback(async (lat, lon) => {
    setPlace([lon, lat]);
    const answer = await point.run(() => esgGet(`${base}/point?lon=${lon.toFixed(6)}&lat=${lat.toFixed(6)}`));
    setReading(answer ? { ...answer, lat, lon } : null);
  }, [base]); // eslint-disable-line react-hooks/exhaustive-deps
  const readMiddle = () => {
    const [lon, lat] = site.content.centre;
    const c = !light && map.current?.getCenter();
    read(c ? c.lat : lat, c ? c.lng : lon);
  };
  const changeMode = (next) => { setMode(next); keepInAddress('mode', next === 'picture' ? '' : next); save.run(async () => {}); };
  const pickBefore = (id) => {
    setBefore(id);
    const from = byId(id);
    if (mode === 'change' && !dated.some((s) => s.id === after && s.source === from.source && s.observed_on > from.observed_on)) setAfter(dated.findLast((s) => s.source === from.source && s.observed_on > from.observed_on)?.id || '');
    setConfirm('');
  };
  const keep = () => save.run(() => esgSend('POST', `${base}/change`, { before_id: before, after_id: after, confirm_id: confirm || null, index }), G('change.saved'));

  const option = (s) => [s.id, `${day(s.observed_on)}, ${G(`source.${s.source}`)}${s.state === 'QUALITY_FAILED' ? ` (${G('time.failed')})` : ''}`];
  const layers = [...(dated[0]?.layers || []), ...(cover ? ['land_cover'] : [])];
  const legendName = mode === 'change' ? 'change' : mode === 'compare' ? common : layer;
  const kind = mode === 'change' ? 'CHANGE' : isCover ? 'CLASS' : 'OBSERVED';
  const alt = mode === 'picture' ? G('pictureAlt', { layer: G(`layer.${layer}`), date: day(shownScene.observed_on) }) : early && late ? `${G(`mode.${mode}`)}: ${G('change.between', { from: day(early.observed_on), to: day(late.observed_on) })}` : '';
  const markers = useMemo(() => (field.data?.items || NOBODY).filter((r) => r.position && r.state !== 'REJECTED').map((r) => r.position), [field.data]);
  const error = first.error || second.error;
  const shown = !first.loading && !second.loading && first.bitmap ? `${mode}:${first.shown}` : '';

  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <Tabs label={G('mode.label')} activeTab={mode} onChange={changeMode} tabs={MODES.map((id) => ({ id, label: G(`mode.${id}`) }))} />
        <div className="grid gap-x-8 gap-y-5 lg:grid-cols-[minmax(0,1fr)_20rem] 3xl:grid-cols-[minmax(0,1fr)_27rem]">
          <div className="min-w-0 space-y-3" aria-busy={Boolean(first.loading || second.loading)}>
            <AtlasMap geometry={site.content.geometry} images={images} field={markers} place={place} alt={alt} name={siteName(site)} mapRef={map} onPick={read} light={light} setLight={setLight} shown={shown} canAsk={overview.live} outside={overview.live && site.content.visibility === 'PUBLIC_AREA'} />
            <p role="status" className="sr-only">{shown ? alt : G('loadingLayer')}</p>
            {error && <Notice error={error} />}
            {mode === 'picture' && !isCover && <TimeLine scenes={dated} chosen={sceneId} onChoose={setSceneId} />}
            {mode === 'compare' && early && late && (
              <div className="space-y-1" data-divider>
                <div className="flex justify-between gap-4 text-ui font-semibold tabular-nums text-fg-primary"><span>← {day(early.observed_on)}</span><span className="text-right">{day(late.observed_on)} →</span></div>
                <input type="range" min="0" max="100" value={Math.round(split * 100)} onChange={(e) => setSplit(Number(e.target.value) / 100)} aria-label={G('compare.split')} aria-valuetext={G('compare.splitText', { percent: Math.round(split * 100), date: day(early.observed_on) })} className="h-11 w-full cursor-ew-resize accent-accent" />
                <p className="text-caption text-fg-secondary">{early.source !== late.source ? G('compare.sensors') : seasonGap(early.observed_on, late.observed_on) > overview.methods.analysis.max_season_gap_days ? G('compare.season', { days: seasonGap(early.observed_on, late.observed_on) }) : G('compare.together')}</p>
              </div>)}
          </div>

          <aside className="min-w-0 space-y-5" aria-label={G('mode.label')}>
            <div className="space-y-3">
              {mode !== 'change' && <Select label={G('layer.label')} value={mode === 'compare' ? common : layer} onChange={(e) => setLayer(e.target.value)} options={layers.filter((l) => mode === 'picture' || l !== 'land_cover').map((l) => [l, G(`layer.${l}`)])} />}
              {mode !== 'picture' && (
                <FilterBar label={G('mode.label')} className="!grid sm:!grid lg:!grid-cols-1">
                  <Select label={G('compare.before')} value={before} onChange={(e) => pickBefore(e.target.value)} options={dated.slice(0, mode === 'change' ? -1 : undefined).map(option)} />
                  <Select label={G('compare.after')} value={after} onChange={(e) => { setAfter(e.target.value); setConfirm(''); }} options={(mode === 'change' ? laterOnes : dated).map(option)} />
                  {mode === 'change' && <Select label={G('change.confirm')} hint={G('change.confirmHint')} value={confirm} onChange={(e) => setConfirm(e.target.value)} options={[['', G('change.noConfirm')], ...laterOnes.filter((s) => s.id !== after).map(option)]} />}
                  {mode === 'change' && <Select label={G('change.index')} value={index} onChange={(e) => setIndex(e.target.value)} options={['ndvi', 'nbr'].map((i) => [i, G(`change.${i}`)])} />}
                </FilterBar>)}
              <KindChip kind={kind} />
              {mode !== 'change' && <p className="text-ui text-fg-secondary">{G(`layerNote.${mode === 'compare' ? common : layer}`)}</p>}
              <Legend legend={overview.legends[legendName]} name={legendName} />
              {mode === 'picture' && !light && (
                <label className="block text-caption font-medium text-fg-secondary">{G('opacity')}<input type="range" min="0" max="100" value={strength * 100} onChange={(e) => setStrength(e.target.value / 100)} className="mt-1 h-8 w-full accent-accent" /></label>)}
              {mode === 'picture' && <Button size="sm" onClick={() => setAbout(shownScene)}>{G('showEvidence')}</Button>}
            </div>
            {mode === 'change' && (comparable ? <ChangeResult {...{ change, legend: overview.legends.change, site, scenes: [early, late, byId(confirm)].filter(Boolean), setAbout }} onKeep={can.write ? keep : null} save={save} onEvidence={onEvidence} /> : <p className="text-ui text-fg-secondary">{G('change.choose')}</p>)}
            {isCover && <Hectares title={G('scene.parts')} rows={cover.quality.hectares} group="cover" legend={overview.legends.land_cover} total={site.content.area_ha} />}
          </aside>
        </div>
      </div>

      <Panel title={G('series.title')} description={G('series.note')}>
        <Loading state={series}>{series.data && <SeriesChart series={series.data} chosen={mode === 'picture' ? sceneId : null} onChoose={(id) => { if (byId(id)) { setSceneId(id); setLayer((l) => (l === 'land_cover' ? 'ndvi' : l)); changeMode('picture'); } }} />}</Loading>
      </Panel>

      <Panel title={G('point.title')} description={G('point.hint')} actions={<Button size="sm" onClick={readMiddle} loading={point.busy}>{G('point.read')}</Button>}>
        <Notice error={point.error} />
        {reading && (
          <div className="space-y-2" data-point>
            <p className="text-ui font-medium tabular-nums text-fg-primary">{G('point.at', { lat: reading.lat.toFixed(4), lon: reading.lon.toFixed(4) })}</p>
            <Table caption={G('point.asTable')} rows={reading.items} rowKey="scene_id" narrow columns={[
              { key: 'date', label: G('series.date'), render: (r) => <>{day(r.date)}<span className="block text-caption text-fg-muted">{G(`source.${r.source}`)}</span></> },
              { key: 'quality', label: G('point.seen'), render: (r) => (r.source === 'worldcover' ? G(`cover.${r.land_cover}`) : G(`quality.${r.quality}`)) },
              { key: 'ndvi', label: G('point.ndvi'), align: 'right', render: (r) => twoPlaces(r.ndvi) }, { key: 'mndwi', label: G('point.mndwi'), align: 'right', render: (r) => twoPlaces(r.mndwi) }]} />
            <p className="text-caption text-fg-secondary">{G('point.note')}</p>
          </div>)}
      </Panel>

      <Panel title={G('kind.title')}><KindGuide /></Panel>
      {can.write && <Panel title={G('add.title')} description={G('add.note')}><AddImages site={site} overview={overview} can={can} onDone={reload} hasCover={Boolean(cover)} /></Panel>}
      {about && <SceneDrawer scene={about} legend={overview.legends[about.source === 'worldcover' ? 'land_cover' : 'quality']} total={site.content.area_ha} onClose={() => setAbout(null)} />}
    </div>);
}

function ChangeResult({ change, legend, site, scenes, setAbout, onKeep, save, onEvidence }) {
  const { G, day, code } = useObservatoryTexts();
  const d = change.data;
  if (change.error) return <Failure error={{ message: change.error, fromService: true, code: null }} onRetry={change.reload} />;
  if (!d) return <LoadingState rows={6} />;
  return (
    <div className="space-y-3" data-change={d.status}>
      <h2 className="font-sans text-base font-semibold text-fg-primary">{G('change.between', { from: day(d.dates[0]), to: day(d.dates[1]) })}</h2>
      {d.hectares ? <Hectares title={G('change.asTable')} rows={d.hectares} group="changeClass" legend={legend} total={site.content.area_ha} />
        : <div className="border-l-2 border-border-strong pl-3 text-ui text-fg-secondary"><p className="font-semibold text-fg-primary">{G('change.refused')}</p>{d.reasons.map((r) => <p key={r}>{code('reason', r)}</p>)}</div>}
      <ul className="space-y-2 text-ui text-fg-secondary">{d.warnings.map((w) => <li key={w} data-warning={w} className="border-l-2 border-status-warning pl-3">{G(`warning.${w}`)}</li>)}</ul>
      {d.hectares && <p className="text-caption text-fg-secondary">{G('change.threshold', { threshold: d.threshold.toFixed(2), patch: twoPlaces(d.smallest_patch_ha), shift: twoPlaces(d.shift) })} {G('change.cause')}</p>}
      <div className="flex flex-wrap gap-2">
        {onKeep && d.hectares && <Button size="sm" loading={save.busy} onClick={onKeep}>{G('change.save')}</Button>}
        {scenes.map((s) => <Button key={s.id} size="sm" variant="ghost" onClick={() => setAbout(s)}>{G('scene.product')}: {day(s.observed_on)}</Button>)}
      </div>
      <Notice error={save.error} message={save.message} />
      {save.message && <Button size="sm" variant="link" onClick={onEvidence}>{G('view.evidence')}</Button>}
    </div>);
}
