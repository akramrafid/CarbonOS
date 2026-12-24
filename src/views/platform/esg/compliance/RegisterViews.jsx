'use client';

// The register of regulatory sources with the state each has here, and the history of this section.
import { useState } from 'react';
import { EvidenceDrawer, EvidenceSection } from '../../../../components/ui/EvidenceDrawer';
import { FilterBar } from '../../../../components/ui/FilterBar';
import { esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Select, Table, auditText, personName, useAction, useEsgData } from '../ui';
import { API, useComplianceTexts } from './texts';
import { ReviewForm, Reviews, StateChip, TextArea } from './parts';
import { SourceFacts } from './RequirementViews';

// The next steps the service allows from each state; it checks them again, with the two different people.
const STEPS = { NOT_REVIEWED: ['METHODOLOGY_REVIEWED', 'WITHDRAWN'], METHODOLOGY_REVIEWED: ['APPROVED', 'WITHDRAWN'], APPROVED: ['ACTIVE', 'WITHDRAWN'], ACTIVE: ['SUPERSEDED', 'WITHDRAWN'] };

function SourceForm({ source, onSaved }) {
  const { C } = useComplianceTexts();
  const action = useAction();
  const save = async (e) => {
    e.preventDefault();
    const data = Object.fromEntries([...new FormData(e.currentTarget)].filter(([, v]) => v));
    const id = source?.id || data.id;
    delete data.id;
    if (await action.run(() => esgSend('PUT', `${API}/sources/${encodeURIComponent(id)}`, { ...data, base_version: source?.record?.version || null }), C('source.saved'))) onSaved();
  };
  const field = (name, type = 'text') => <Input key={name} label={C(`source.${name}`)} name={name} type={type} defaultValue={source?.[name] || ''} required={!source && ['title', 'publisher', 'identifier'].includes(name)} />;
  return (
    <form onSubmit={save} className="space-y-4" data-source-form>
      <p className="text-ui text-fg-secondary">{C('source.changeNote')}</p>
      {!source && <Input label={C('source.id')} name="id" required pattern="[a-z0-9\-]{3,60}" />}
      {field('title')}<div className="grid gap-3 sm:grid-cols-2">{field('publisher')}{field('identifier')}{field('version')}{field('effective', 'date')}{field('ended', 'date')}{field('url', 'url')}</div>
      <TextArea label={C('source.note')} name="note" defaultValue={source?.note || ''} rows={3} />
      <Notice error={action.error} message={action.message} />
      <Button type="submit" loading={action.busy}>{C('source.save')}</Button>
    </form>);
}

export function SourcesView({ me, can }) {
  const { C, code } = useComplianceTexts();
  const state = useEsgData(`${API}/sources`);
  const [opened, setOpened] = useState(null);
  const [read, setRead] = useState('');
  const d = state.data;
  const current = opened && d?.items.find((s) => s.id === opened);
  const rows = (d?.items || []).filter((s) => !read || s.read === read);
  return (
    <Panel title={C('source.register')} description={C('source.registerNote')} actions={can.write && <Button size="sm" onClick={() => setOpened('new')}>{C('source.add')}</Button>}>
      <Loading state={state} tall>
        {d && <>
          <p className="text-ui text-fg-secondary">{C('source.checked', { date: d.checked })}</p>
          <FilterBar label={C('worklist.filters')}><Select label={C('source.read')} value={read} onChange={(e) => setRead(e.target.value)} options={[['', C('all')], ...['PRIMARY_TEXT', 'SUMMARY_ONLY', 'NOT_AVAILABLE'].map((x) => [x, C(`read.${x}`)])]} /></FilterBar>
          <Table caption={C('asTable', { what: C('source.register') })} tall rows={rows} rowProps={(s) => ({ 'data-source': s.id })} columns={[
            { key: 'title', label: C('source.title'), render: (s) => <div className="max-w-sm"><span className="font-medium">{s.title}</span><span className="block text-caption text-fg-secondary">{s.publisher}, {s.identifier}</span></div> },
            { key: 'effective', label: C('source.effective'), render: (s) => s.effective || C('source.notInText') }, { key: 'read', label: C('source.read'), render: (s) => <div className="max-w-[12rem]">{code('read', s.read)}</div> },
            { key: 'access', label: C('source.access'), render: (s) => <div className="max-w-[12rem]">{code('access', s.access)}</div> }, { key: 'state', label: C('state.title'), render: (s) => <StateChip value={s.state} /> },
            { key: 'open', label: C('versions.actions'), hideLabel: true, align: 'right', render: (s) => <Button size="sm" onClick={() => setOpened(s.id)}>{C('open')}<span className="sr-only">: {s.title}</span></Button> }]} />
        </>}
      </Loading>
      {(current || opened === 'new') && (
        <EvidenceDrawer title={current?.title || C('source.add')} onClose={() => setOpened(null)}>
          <div className="space-y-6">
            {current && <EvidenceSection title={C('source.section')}><StateChip value={current.state} /><SourceFacts source={current} /></EvidenceSection>}
            {current?.record && <EvidenceSection title={C('review.title')}><Reviews items={current.record.reviews} />
              {can.review && current.record.created_by !== me && STEPS[current.record.state] && <ReviewForm key={current.record.state} record={current.record} decisions={STEPS[current.record.state]} onDone={state.reload} />}</EvidenceSection>}
            {can.write && <EvidenceSection title={C(current ? 'source.change' : 'source.add')}><SourceForm key={current?.record?.id || opened} source={current} onSaved={state.reload} /></EvidenceSection>}
          </div>
        </EvidenceDrawer>)}
    </Panel>);
}

const PAGE = 50;
export function HistoryView() {
  const { C, t, language } = useComplianceTexts();
  const [offset, setOffset] = useState(0);
  const state = useEsgData(`${API}/history?limit=${PAGE}&offset=${offset}`);
  const d = state.data;
  return (
    <Panel title={C('history.title')} description={C('history.note')}>
      <Loading state={state} tall empty={C('history.none')}>
        {d && <>
          <Table caption={C('asTable', { what: C('history.title') })} tall rows={d.items} columns={[
            { key: 'at', label: C('history.when'), render: (h) => formatMoment(h.at, language) }, { key: 'actor', label: C('history.who'), render: (h) => personName(h.actor, t) },
            { key: 'action', label: C('history.what'), render: (h) => auditText(h.action, t) }, { key: 'entity_id', label: C('history.record'), render: (h) => <span className="font-mono text-caption">{h.entity_id.slice(0, 8)}{h.data?.version && ` v${h.data.version}`}</span> }]} />
          {d.total > PAGE && <div className="flex gap-2"><Button size="sm" disabled={!offset} onClick={() => setOffset(offset - PAGE)}>{C('history.newer')}</Button><Button size="sm" disabled={offset + PAGE >= d.total} onClick={() => setOffset(offset + PAGE)}>{C('history.older')}</Button></div>}
        </>}
      </Loading>
    </Panel>);
}
