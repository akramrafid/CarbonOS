'use client';

// Where one image comes from, and the search for more of them in the public archives.
import { useState } from 'react';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { esgGet, esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Input, Notice, Select, Table, useAction } from '../ui';
import { Hectares, KindChip, StateChip } from './parts';
import { GEO, useObservatoryTexts } from './texts';

export function CheckButton({ id, label }) {
  const { G } = useObservatoryTexts();
  const action = useAction();
  const [outcome, setOutcome] = useState(null);
  const check = async () => { const r = await action.run(() => esgGet(`${GEO}/records/${id}/check`)); setOutcome(r?.outcome || null); };
  return (
    <div className="space-y-2">
      <Button size="sm" loading={action.busy} onClick={check}>{label || G('check.action')}</Button>
      {outcome && <p role="status" data-check={outcome} className={`border-l-2 pl-3 text-ui ${outcome === 'SAME' ? 'border-status-info text-fg-secondary' : 'border-status-danger text-status-danger'}`}>{G(`check.${outcome}`)}</p>}
      <Notice error={action.error} />
    </div>);
}

export function SceneDrawer({ scene: s, legend, total, onClose }) {
  const { G, language, percent, day } = useObservatoryTexts();
  const cover = s.source === 'worldcover';
  return (
    <EvidenceDrawer title={G('scene.title')} subtitle={`${G(`source.${s.source}`)}, ${day(s.observed_on)}`} onClose={onClose} data-scene-drawer={s.item_id}>
      <div className="space-y-6">
        <div className="flex flex-wrap gap-x-5 gap-y-1"><KindChip kind={cover ? 'CLASS' : 'OBSERVED'} /><StateChip value={s.state} /></div>
        {s.outline_changed && <Notice error={G('scene.old')} />}
        <FactList>
          <Fact label={G('scene.taken')}>{cover ? s.observed_on.slice(0, 4) : formatMoment(s.datetime, language, 'second')}</Fact><Fact label={G('scene.satellite')}>{s.platform || G(`source.${s.source}`)}</Fact>
          <Fact label={G('scene.level')}>{s.level}</Fact><Fact label={G('scene.resolution')}>{s.coarse_resolution_m && s.coarse_resolution_m !== s.resolution_m ? G('scene.coarse', { m: s.resolution_m, c: s.coarse_resolution_m }) : G('scene.metres', { m: s.resolution_m })}</Fact>
          <Fact label={G('scene.usable')}>{percent(s.quality.valid_share)} %</Fact><Fact label={G('scene.cloud')}>{s.cloud_cover_scene == null ? null : `${Math.round(s.cloud_cover_scene * 10) / 10} %`}</Fact>
          <Fact label={G('scene.sun')}>{s.sun_elevation == null ? null : `${Math.round(s.sun_elevation)}°`}</Fact><Fact label={G('scene.projection')}>EPSG:{s.epsg}</Fact>
          <Fact label={G('scene.product')} wide>{s.item_id}</Fact>
          {s.processing_baseline && <Fact label={G('scene.baseline')}>{s.processing_baseline}</Fact>}
          {s.offset_note && <Fact label={G('scene.brightness')} wide>{s.offset_note}</Fact>}
          <Fact label={G('scene.credit')} wide>{s.attribution}</Fact><Fact label={G('scene.licence')} wide>{s.licence}</Fact>
          <Fact label={G('scene.fetched')}>{formatMoment(s.fetched_at, language)}</Fact>
          <Fact label={G('scene.fingerprint')} wide><code className="break-all text-caption">{s.scene_sha256}</code></Fact>
        </FactList>
        {s.catalogue_url && <a href={s.catalogue_url} target="_blank" rel="noreferrer" className="inline-flex min-h-[44px] items-center text-ui font-semibold text-accent underline underline-offset-2">{G('scene.catalogue')}</a>}
        <EvidenceSection title={G('scene.parts')}><Hectares title={G('scene.parts')} rows={s.quality.hectares} group={cover ? 'cover' : 'quality'} legend={legend} total={total} /></EvidenceSection>
        <CheckButton id={s.id} label={G('scene.check')} />
      </div>
    </EvidenceDrawer>);
}

const today = () => new Date().toISOString().slice(0, 10);
const yearAgo = () => { const d = new Date(); d.setUTCDate(d.getUTCDate() - 364); return d.toISOString().slice(0, 10); };

export function AddImages({ site, overview, can, onDone, hasCover = false }) {
  const { G, day } = useObservatoryTexts();
  const action = useAction();
  const [found, setFound] = useState(null);
  const base = `${GEO}/sites/${site.site_id}`;
  if (!can.write) return <p className="text-ui text-fg-secondary">{G('field.readOnly')}</p>;
  if (!overview.live) return <p className="text-ui text-fg-secondary" data-live-off>{G('add.off')}</p>;
  const search = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    const answer = await action.run(() => esgGet(`${base}/search?${new URLSearchParams(f)}`));
    if (answer) setFound({ source: f.source, items: answer.items });
  };
  const store = async (source, item) => { if (await action.run(() => esgSend('POST', `${base}/scenes`, { source, item_id: item }), G('add.done'))) { setFound((f) => f && { ...f, items: f.items.map((i) => (i.item_id === item ? { ...i, stored: true } : i)) }); onDone(); } };
  return (
    <div className="space-y-4" data-add-images>
      <form onSubmit={search} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5 lg:items-end">
        <Select label={G('add.source')} name="source" options={['sentinel-2', 'landsat'].map((s) => [s, G(`source.${s}`)])} />
        <Input type="date" label={G('add.from')} name="start" required defaultValue={yearAgo()} max={today()} /><Input type="date" label={G('add.to')} name="end" required defaultValue={today()} max={today()} />
        <Input type="number" label={G('add.cloud')} name="max_cloud" required min={0} max={100} defaultValue={20} />
        <Button type="submit" loading={action.busy}>{G('add.search')}</Button>
      </form>
      <Notice error={action.error} message={action.message} />
      {action.busy && <p className="text-caption text-fg-secondary">{G('add.slow')}</p>}
      {found && (found.items.length === 0 ? <p className="text-ui text-fg-secondary">{G('add.none')}</p> : (
        <Table caption={G('table', { name: G('add.title') })} rows={found.items} rowKey="item_id" narrow columns={[
          { key: 'date', label: G('series.date'), render: (i) => <>{day(i.datetime)}<span className="block break-all text-caption text-fg-muted">{i.item_id}</span></> },
          { key: 'cloud', label: G('scene.cloud'), align: 'right', render: (i) => (i.cloud_cover_scene == null ? '—' : `${Math.round(i.cloud_cover_scene)} %`) },
          { key: 'do', label: G('add.store'), hideLabel: true, align: 'right', render: (i) => (i.stored ? G('add.stored') : <Button size="sm" disabled={action.busy} aria-label={`${G('add.store')}: ${day(i.datetime)}`} onClick={() => store(found.source, i.item_id)}>{G('add.store')}</Button>) }]} />))}
      {!hasCover && <Button size="sm" variant="ghost" disabled={action.busy} onClick={() => store('worldcover', null)}>{G('add.cover')}</Button>}
    </div>);
}
