'use client';

import { useEffect, useState } from 'react';
import { EmptyState } from '../../../../components/ui/States';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, Table, useAction, useEsgData } from '../ui';
import { CATEGORIES, STAGES } from './carbonModel';
import ProjectForm from './ProjectForm';
import { Chip, Quiet, Tag } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const PAGE = 50;
const NOTHING = { q: '', category: '', stage: '' };

export default function ProjectList({ can, isDemo, facilities, onOpen }) {
  const { C } = useCarbonTexts();
  const [typed, setTyped] = useState('');
  const [filter, setFilter] = useState(NOTHING);
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(false);
  const [tried, setTried] = useState(null);
  const demo = useAction();
  const query = new URLSearchParams(Object.entries({ ...filter, limit: String(PAGE), offset: String(offset) }).filter(([, v]) => v && v !== '0'));
  const list = useEsgData(`${CARBON}/projects?${query}`);
  const choose = (part) => { setFilter((f) => ({ ...f, ...part })); setOffset(0); };
  useEffect(() => { // the service is asked when the typing pauses
    const timer = setTimeout(() => setFilter((f) => (f.q === typed.trim() ? f : { ...f, q: typed.trim() })), 250);
    return () => clearTimeout(timer);
  }, [typed]);
  const load = async () => { const done = await demo.run(() => esgSend('POST', `${CARBON}/demonstration`)); if (done) { setTried(done.tried); list.reload(); } };
  if (creating) return <ProjectForm can={can} facilities={facilities} onCancel={() => setCreating(false)} onDone={(p) => onOpen(p.id)} />;
  const data = list.data;
  const place = (id) => facilities.find((f) => f.id === id)?.name;
  const searching = Boolean(typed || filter.category || filter.stage);
  const example = (p) => p.data_origin === 'FICTIONAL_DEMONSTRATION';
  return (
    <Panel title={C('list.title')} description={C('list.note')} actions={can.write && data?.all > 0 && <Button onClick={() => setCreating(true)}>{C('list.create')}</Button>}>
      {tried && <Tried rows={tried} />}
      {(searching || data?.all > 0) && (
        <div className="grid gap-4 sm:grid-cols-3" role="search">
          <Input type="search" label={C('list.search')} value={typed} maxLength={100} onChange={(e) => setTyped(e.target.value)} />
          <Select label={C('list.category')} value={filter.category} onChange={(e) => choose({ category: e.target.value })} options={[['', C('list.all')], ...CATEGORIES.map((x) => [x, C(`category.${x}`)])]} />
          <Select label={C('list.stage')} value={filter.stage} onChange={(e) => choose({ stage: e.target.value })} options={[['', C('list.all')], ...STAGES.map((x) => [x, C(`stage.${x}`)])]} />
        </div>)}
      <Loading state={{ ...list, data: data && {} }}>{data && (data.all === 0 ? (
        <EmptyState title={C('list.empty')} action={(can.write || undefined) && (
          <div className="space-y-3">
            {isDemo && <Quiet>{C('list.loadNote')}</Quiet>}
            <div className="flex flex-wrap gap-3">{isDemo && <Button variant="primary" loading={demo.busy} onClick={load} data-load-example>{C('list.load')}</Button>}<Button onClick={() => setCreating(true)}>{C('list.create')}</Button></div>
            <Notice error={demo.error} />
          </div>)}>{C('list.emptyNote')}{!can.write && ` ${C('list.readOnly')}`}</EmptyState>
      ) : (
        <>
          <p className="flex flex-wrap gap-x-6 gap-y-1 text-ui text-fg-secondary"><span data-count={data.total}>{C('list.count', { count: data.total })}</span><span data-validated={data.validated_outside}>{C('list.validated', { count: data.validated_outside })}</span></p>
          {data.items.length === 0 ? <Quiet>{C('list.nothing')}</Quiet> : (
            <Table caption={C('asTable', { title: C('list.title') })} rows={data.items} rowProps={(p) => ({ 'data-project': p.id })} columns={[
              { key: 'name', label: C('list.name'), render: (p) => <span className="flex flex-col items-start gap-1 max-sm:items-end"><Button variant="link" className="!whitespace-normal text-left max-sm:text-right" onClick={() => onOpen(p.id)}>{p.name}</Button>{example(p) && <Tag data-example>{C('example')}</Tag>}</span> },
              { key: 'category', label: C('list.category'), render: (p) => <span>{C(`category.${p.category}`)}{p.facility_id && <span className="block text-caption text-fg-muted">{place(p.facility_id) || '—'}</span>}</span> },
              { key: 'stage', label: C('list.stage'), render: (p) => <Chip group="stage" value={p.stage} /> },
              { key: 'evidence', label: C('list.evidence'), align: 'right' },
              { key: 'outside', label: C('list.outside'), render: (p) => <StatusChip tone={p.outside_validation ? 'info' : 'neutral'} className="!whitespace-normal">{C(p.outside_validation ? 'list.recorded' : 'list.noneRecorded')}</StatusChip> },
            ]} />)}
          {data.total > PAGE && (
            <div className="flex flex-wrap items-center gap-3 text-ui text-fg-secondary"><span>{C('place', { from: offset + 1, to: Math.min(offset + PAGE, data.total), all: data.total })}</span>
              <Button size="sm" disabled={!offset} onClick={() => setOffset(Math.max(0, offset - PAGE))}>{C('before')}</Button><Button size="sm" disabled={offset + PAGE >= data.total} onClick={() => setOffset(offset + PAGE)}>{C('more')}</Button></div>)}
        </>))}</Loading>
    </Panel>);
}

/** The example tried these things while it was loaded, and the service refused them. */
function Tried({ rows }) {
  const { C } = useCarbonTexts();
  return (
    <section aria-label={C('list.tried')} className="space-y-2 border-l-2 border-border-strong pl-4" data-tried>
      <h3 className="text-base font-semibold text-fg-primary">{C('list.tried')}</h3>
      <ul className="space-y-1 text-ui text-fg-secondary">{rows.map((r) => <li key={r.attempt} data-refused={r.refused}>{C(`list.attempt.${r.attempt}`)}: <strong className="font-semibold text-fg-primary">{C(r.refused ? 'list.refused' : 'list.notRefused')}</strong></li>)}</ul>
    </section>);
}
