'use client';

// Field records of one site: write one, send what waits on this device, read what the organization received, and see what a
// method would still need.
import { useCallback, useEffect, useState } from 'react';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { Button, Loading, Notice, Panel, Table, errorText, personName, useEsgData } from '../ui';
import FieldForm from './FieldForm';
import { RecordDrawer } from './RecordDrawer';
import { KindChip, StateChip } from './parts';
import { dropDraft, keepDraft, listDrafts, sendDraft } from './drafts';
import { GEO, useObservatoryTexts } from './texts';

function useOnline() {
  const [online, setOnline] = useState(true);
  useEffect(() => {
    const look = () => setOnline(navigator.onLine);
    look();
    window.addEventListener('online', look);
    window.addEventListener('offline', look);
    return () => { window.removeEventListener('online', look); window.removeEventListener('offline', look); };
  }, []);
  return online;
}

export default function FieldView({ site, overview, can, me, org }) {
  const { G, t, day } = useObservatoryTexts();
  const base = `${GEO}/sites/${site.site_id}`;
  const records = useEsgData(`${base}/records?kind=FIELD`);
  const assessment = useEsgData(`${base}/assessment`);
  const [opened, setOpened] = useState(null);
  const refresh = () => { records.reload(); assessment.reload(); };
  return (
    <div className="space-y-8">
      {can.write && site.precise ? <Write {...{ site, overview, refresh }} owner={`${org.id}:${me}`} /> : <p className="text-ui text-fg-secondary">{G('field.readOnly')}</p>}
      <Panel title={G('field.received')} description={G('kindNote.FIELD')}>
        <Loading state={records} empty={G('field.receivedNone')}>
          <Table caption={G('table', { name: G('field.received') })} rows={records.data?.items || []} rowProps={(r) => ({ 'data-field-record': r.type })} columns={[
            { key: 'type', label: G('field.what'), render: (r) => <><span className="font-medium">{G(`type.${r.type}`)}</span><span className="block text-caption text-fg-muted">{day(r.observed_on)}, {personName(r.created_by, t)}</span></> },
            { key: 'documents', label: G('field.documents'), align: 'right', render: (r) => r.summary?.documents ?? '—' },
            { key: 'state', label: G('scene.state'), render: (r) => <StateChip value={r.state} /> },
            { key: 'do', label: G('field.details'), hideLabel: true, render: (r) => <Button size="sm" aria-label={`${G('field.open')}: ${r.title}`} onClick={() => setOpened(r.id)}>{G('field.open')}</Button> }]} />
        </Loading>
      </Panel>
      <Loading state={assessment}>{assessment.data && <Missing data={assessment.data} />}</Loading>
      {opened && <RecordDrawer id={opened} {...{ me, can }} onClose={() => setOpened(null)} onChanged={refresh} />}
    </div>);
}

function Write({ site, overview, owner, refresh }) {
  const { G, day } = useObservatoryTexts();
  const online = useOnline();
  const [drafts, setDrafts] = useState([]);
  const [busy, setBusy] = useState(null);
  const [sent, setSent] = useState(0);
  const look = useCallback(() => listDrafts(owner).then(setDrafts, () => setDrafts([])), [owner]);
  useEffect(() => { look(); }, [look]);
  const send = async (list) => {
    let done = 0;
    setSent(0);
    for (const draft of list) {
      setBusy(draft.key);
      try { await sendDraft(draft); done += 1; } catch (e) {
        const now = (await listDrafts(owner)).find((d) => d.key === draft.key) || draft;
        await keepDraft({ ...now, failed: errorText(e) });
        if (e?.status === 0) break; // no connection: the others wait too
      }
    }
    setBusy(null);
    setSent(done);
    await look();
    if (done) refresh();
  };
  return (
    <>
      <Panel title={G('field.title')} description={G('field.note')}>
        <FieldForm {...{ site, overview, owner }} onKept={() => { setSent(0); look(); }} onSent={() => { setSent(1); refresh(); }} />
      </Panel>
      <Panel title={G('field.drafts')} description={G('field.draftsNote')} data-drafts={drafts.length}
        actions={<div className="flex items-center gap-4"><StatusChip tone={online ? 'info' : 'waiting'} data-online={online}>{online ? G('field.online') : G('field.offline')}</StatusChip>
          {drafts.length > 1 && <Button disabled={!online || Boolean(busy)} onClick={() => send(drafts)}>{G('field.sendAll')}</Button>}</div>}>
        <Notice message={sent ? G('field.sent', { count: sent }) : null} />
        {drafts.length === 0 ? <p className="text-ui text-fg-secondary">{G('field.none')}</p> : (
          <ul className="divide-y divide-border-subtle border-y border-border-subtle">{drafts.map((d) => (
            <li key={d.key} className="flex flex-wrap items-center justify-between gap-3 py-3" data-draft={d.record.type}>
              <div className="min-w-0 text-ui"><p className="font-medium text-fg-primary">{G(`type.${d.record.type}`)}, {day(d.record.observed_on)}</p>
                <p className="text-fg-secondary">{d.siteName}{d.photos.length ? `, ${G('field.photoCount', { count: d.photos.length })}` : ''}</p>
                {d.failed && busy !== d.key && <p className="text-status-danger">{G('field.failed', { reason: d.failed })}</p>}</div>
              <div className="flex gap-2"><Button size="sm" variant="primary" loading={busy === d.key} disabled={!online || Boolean(busy)} onClick={() => send([d])}>{G('field.send')}</Button>
                <Button size="sm" variant="ghost" disabled={Boolean(busy)} onClick={() => dropDraft(d.key).then(look)}>{G('field.delete')}</Button></div>
            </li>))}</ul>)}
      </Panel>
    </>);
}

function Missing({ data }) {
  const { G } = useObservatoryTexts();
  const lists = [['rice', data.rice], ['coast', data.coast], ...data.biochar.map((b) => ['biochar', b])].filter(([, l]) => l);
  return (
    <Panel title={G('field.still')} description={G('field.stillNote')}>
      <div className="grid gap-8 md:grid-cols-2" data-missing-evidence>
        {lists.map(([id, l], i) => (
          <div key={`${id}-${i}`} className="space-y-2">
            <h3 className="text-base font-semibold text-fg-primary">{G(`practice.${id}`)}</h3>
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1"><StateChip value={l.status} group="status" /><span className="text-caption text-fg-muted">{G('practice.of', { method: l.methodology })}</span></div>
            {l.problems?.map((p) => <p key={p} className="border-l-2 border-status-danger pl-3 text-ui text-fg-primary">{G(`need.${p}`)}</p>)}
            {l.missing.length ? <ul className="space-y-1 text-ui text-fg-secondary">{l.missing.map((m) => <li key={m} data-need={m} className="flex items-baseline gap-2"><span aria-hidden="true" className="h-2.5 w-2.5 shrink-0 rounded-sm border border-border-strong" />{G(`need.${m}`)}</li>)}</ul> : <p className="text-ui text-fg-secondary">{G('field.complete')}</p>}
          </div>))}
        <div className="space-y-2">
          <h3 className="text-base font-semibold text-fg-primary">{G('practice.plots')}</h3>
          <div className="flex flex-wrap gap-x-4 gap-y-1"><StateChip value={data.biomass_map.status} group="status" /><KindChip kind="MODEL" /></div>
          <p className="text-ui text-fg-secondary">{G('kindNote.MODEL')}</p>
          <p className="text-ui text-fg-secondary">{G('field.plots', { count: data.plots.accepted, needed: data.biomass_map.plots_needed })}</p>
          <p className="text-ui text-fg-secondary">{G('field.points', { count: data.land_cover_points })}</p>
          {lists.length === 0 && <p className="text-ui text-fg-secondary">{G('field.noList')}</p>}
        </div>
      </div>
    </Panel>);
}
