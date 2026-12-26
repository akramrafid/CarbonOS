'use client';

// Blocks of units as a registry issued them. This book copies; it issues nothing, moves nothing and makes up no number.
import { useMemo, useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Panel, Select, Table, formatQuantity, useEsgData } from '../ui';
import { divide, serials } from './carbonModel';
import { Area, Chip, Decide, Fact, FactList, Folded, Form, Quiet, Said, Tag, grid } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const KINDS = ['RETIRED', 'CANCELLED', 'TRANSFERRED', 'REVERSED'];
const HATCH = { backgroundImage: 'repeating-linear-gradient(135deg, currentColor 0 1px, transparent 1px 5px)' };
const LOOK = { LEFT: 'bg-bg-muted', RETIRED: 'bg-status-info', CANCELLED: 'bg-fg-muted', TRANSFERRED: 'bg-fg-secondary' };

export default function UnitsView({ project, can, me, isDemo, onOpen }) {
  const { C } = useCarbonTexts();
  const state = useEsgData(`${CARBON}/units${project ? `?project_id=${project.id}` : ''}`);
  const names = useEsgData(project ? null : `${CARBON}/projects?limit=200`).data?.items || [];
  const [said, setSaid] = useState(null);
  const d = state.data;
  const simulated = d?.summary.nature === 'SIMULATED';
  const saved = () => { setSaid(C('form.saved')); state.reload(); };
  return (
    <Panel title={C('units.title')} description={C('units.note')}>
      <Loading state={state} empty={C('units.none')}>{d && (
        <div className="space-y-8" data-units={d.summary.nature}>
          {simulated && <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-ui text-fg-secondary"><Tag data-simulated>{C('simulated')}</Tag>{C('units.simulatedNote')}</p>}
          <Said>{said}</Said>
          {d.items.map((lot) => <Lot key={lot.id} lot={lot} name={names.find((p) => p.id === lot.project_id)?.name} {...{ can, me, isDemo, onOpen }} inside={Boolean(project)} onSaved={saved} />)}
        </div>)}</Loading>
      {project ? can.write && !can.facilityOnly && project.stage !== 'WITHDRAWN' && <Folded label={C('units.addLot')} name="lot">{(close) => <LotForm id={project.id} isDemo={isDemo} onCancel={close} onDone={() => { close(); saved(); }} />}</Folded> : <Quiet>{C('units.perProject')}</Quiet>}
    </Panel>);
}

function Lot({ lot, name, can, me, isDemo, onOpen, inside, onSaved }) {
  const { C, day, signed } = useCarbonTexts();
  const amount = (n) => C('units.tonnes', { amount: formatQuantity(n) });
  const parts = divide(lot);
  const sums = [['LEFT', lot.left_quantity], ...KINDS.slice(0, 3).map((k) => [k, lot[`${k.toLowerCase()}_quantity`]]), ['WAITING', lot.waiting_quantity]].filter(([k, n]) => n > 0 || k === 'LEFT');
  const word = (k) => (k === 'LEFT' ? C('units.left') : k === 'WAITING' ? C('units.waiting') : C(`units.kind.${k}`));
  const confirmed = lot.state === 'ACCEPTED';
  return (
    <article className="space-y-4 border-t border-border-subtle pt-6 first:border-0 first:pt-0" data-lot={lot.id} data-lot-state={lot.state} aria-label={serials(lot)}>
      <header className="space-y-1">
        <h3 className="break-all font-mono text-ui font-semibold text-fg-primary">{serials(lot)}</h3>
        <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-ui text-fg-secondary"><Tag data-nature={lot.nature}>{C(`unitNature.${lot.nature}`)}</Tag><Chip group="state" value={lot.state} /><span>{amount(lot.quantity)}</span>{!inside && name && <Button variant="link" onClick={() => onOpen(lot.project_id, 'units')}>{name}</Button>}</p>
      </header>
      {confirmed && (
        <figure className="space-y-2">
          <div role="img" aria-label={`${C('units.strip', { first: lot.first_no, last: lot.last_no })}: ${sums.map(([k, n]) => `${word(k)} ${amount(n)}`).join(', ')}`} className="flex h-7 w-full gap-0.5 overflow-hidden" data-strip>
            {parts.map((x) => <span key={x.from} data-kind={x.kind} title={`${word(x.kind === 'UNLISTED' ? 'WAITING' : x.kind)}: ${serials(lot, x.from, x.to)}`} className={`min-w-[2px] border border-border-strong ${LOOK[x.kind] || 'text-status-warning'}`} style={{ flex: `${x.share} 1 0`, ...(LOOK[x.kind] ? {} : HATCH) }} />)}
          </div>
          <figcaption><dl className="flex flex-wrap gap-x-6 gap-y-1 text-ui">{sums.map(([k, n]) => <div key={k} className="flex items-center gap-2" data-sum={k}><span aria-hidden="true" className={`h-3 w-3 border border-border-strong ${LOOK[k] || 'text-status-warning'}`} style={LOOK[k] ? undefined : HATCH} /><dt className="text-fg-secondary">{word(k)}</dt><dd className="font-semibold tabular-nums text-fg-primary">{amount(n)}</dd></div>)}</dl></figcaption>
        </figure>)}
      <FactList>
        <Fact label={C('units.programme')}>{lot.programme}</Fact><Fact label={C('units.vintage')}>{day(lot.vintage_start, lot.vintage_end)}</Fact><Fact label={C('units.holder')}>{lot.holder}</Fact>
        <Fact label={C('units.registry')}>{lot.registry_reference}</Fact><Fact label={C('units.issuance')}>{lot.issuance_reference}</Fact><Fact label={C('history.who')}>{signed(lot)}</Fact>
      </FactList>
      {lot.state === 'WAITING' && can.review && <Decide path={`${CARBON}/units/${lot.id}/decision`} own={lot.created_by === me} onDone={onSaved} name="lot-decision" />}
      {confirmed && (
        <section className="space-y-3" aria-label={C('units.entries')}>
          <h4 className="text-ui font-semibold text-fg-primary">{C('units.entries')}</h4>
          {lot.entries.length === 0 ? <Quiet>{C('units.noEntries')}</Quiet> : (
            <Table caption={C('asTable', { title: C('units.entries') })} rows={lot.entries} rowProps={(e) => ({ 'data-entry': e.kind })} columns={[
              { key: 'kind', label: C('units.what'), render: (e) => <span>{C(`units.kind.${e.kind}`)}{e.counterpart && <span className="block text-caption text-fg-muted">{e.counterpart}</span>}</span> },
              { key: 'numbers', label: C('units.numbers'), render: (e) => <span className="break-all font-mono text-caption">{e.first_no}–{e.last_no}</span> },
              { key: 'quantity', label: C('units.quantity'), align: 'right', render: (e) => formatQuantity(e.quantity) },
              { key: 'day', label: C('units.day'), render: (e) => day(e.effective_on) },
              { key: 'ref', label: C('units.entryRef'), render: (e) => <span className="break-all">{e.registry_reference}</span> },
              { key: 'state', label: C('record.decisions'), render: (e) => <Chip group="state" value={e.state} /> },
            ]} />)}
          {lot.entries_total > lot.entries.length && <Quiet>{C('units.shown', { shown: lot.entries.length, all: lot.entries_total })}</Quiet>}
          {can.review && lot.entries.filter((e) => e.state === 'WAITING').map((e) => <div key={e.id} className="space-y-2" data-waiting-entry><p className="text-ui font-medium text-fg-primary">{C(`units.kind.${e.kind}`)}: {serials(lot, e.first_no, e.last_no)}</p><Decide path={`${CARBON}/entries/${e.id}/decision`} own={e.created_by === me} onDone={onSaved} name="entry-decision" /></div>)}
        </section>)}
      <div className="flex flex-wrap items-start gap-3">
        {confirmed && can.write && <Folded label={C('units.addEntry')} name="entry">{(close) => <EntryForm lot={lot} isDemo={isDemo} onCancel={close} onDone={() => { close(); onSaved(); }} />}</Folded>}
        {confirmed && can.review && <TakeBack lot={lot} me={me} onDone={onSaved} />}
      </div>
    </article>);
}

/** A mistake in this book is taken back by two people. What a registry did cannot be undone here. */
function TakeBack({ lot, me, onDone }) {
  const { C } = useCarbonTexts();
  const rows = [{ ...lot, path: `units/${lot.id}`, name: `${C('units.block')} ${serials(lot)}` }, ...lot.entries.filter((e) => e.state === 'ACCEPTED').map((e) => ({ ...e, path: `entries/${e.id}`, name: `${C(`units.kind.${e.kind}`)} ${serials(lot, e.first_no, e.last_no)}` }))];
  const [path, setPath] = useState(rows[0].path);
  const row = rows.find((r) => r.path === path) || rows[0];
  const asked = row.events.find((e) => e.code === 'VOID_PROPOSED');
  return (
    <Folded label={C('units.takeBack')} name="take-back">{(close) => (
      <Form name="take-back" submit={C(asked ? 'units.confirmTakeBack' : 'units.takeBack')} disabled={asked?.actor === me} send={(v) => esgSend('POST', `${CARBON}/${row.path}/take-back`, { reason: v.reason })} onDone={() => { close(); onDone(); }}>
        <Quiet>{C('units.takeBackNote')}</Quiet>
        <Select label={C('history.about')} value={row.path} onChange={(e) => setPath(e.target.value)} options={rows.map((r) => [r.path, r.name])} />
        {asked && <Quiet>{C('units.takeBackAsked')}</Quiet>}
        <Area name="reason" label={C('units.reason')} required minLength={3} />
      </Form>)}</Folded>);
}

function Proof({ isDemo }) {
  const { C } = useCarbonTexts();
  const items = useEsgData(isDemo ? null : `${CARBON}/evidence-choices?source=DOCUMENT`).data?.items || [];
  return isDemo ? null : <Select name="evidence_id" key={items.length} required label={C('units.document')} options={[['', C('outside.chooseDocument')], ...items.map((x) => [x.id, x.label])]} />;
}

function LotForm({ id, isDemo, onDone, onCancel }) {
  const { C } = useCarbonTexts();
  const key = useMemo(() => crypto.randomUUID(), []);
  const send = (v) => esgSend('POST', `${CARBON}/projects/${id}/units`, { ...v, suffix: v.suffix || '', first_no: Number(v.first_no), last_no: Number(v.last_no), quantity: Number(v.quantity), evidence_id: v.evidence_id || null, client_key: key });
  return (
    <Form name="lot" submit={C('units.saveLot')} send={send} onDone={onDone} onCancel={onCancel}>
      <div className={grid}>
        <Input name="programme" required maxLength={80} label={C('units.programme')} /><Input name="registry_reference" required maxLength={120} label={C('units.registry')} /><Input name="issuance_reference" required maxLength={120} label={C('units.issuance')} />
        <Input name="prefix" required maxLength={80} label={C('units.prefix')} hint={isDemo ? C('units.simPrefix') : undefined} defaultValue={isDemo ? 'SIM-' : ''} /><Input name="suffix" maxLength={120} label={`${C('units.suffix')} (${C('optional')})`} /><Input name="holder" required maxLength={200} label={C('units.holder')} />
        <Input type="number" name="first_no" required min="0" step="1" label={C('units.from')} /><Input type="number" name="last_no" required min="0" step="1" label={C('units.to')} /><Input type="number" name="quantity" required min="1" step="1" label={C('units.quantity')} />
        <Input type="date" name="vintage_start" required label={C('units.vintageStart')} /><Input type="date" name="vintage_end" required label={C('units.vintageEnd')} /><Proof isDemo={isDemo} />
      </div>
    </Form>);
}

function EntryForm({ lot, isDemo, onDone, onCancel }) {
  const { C } = useCarbonTexts();
  const key = useMemo(() => crypto.randomUUID(), []);
  const [kind, setKind] = useState('RETIRED');
  const send = (v) => esgSend('POST', `${CARBON}/units/${lot.id}/entries`, { ...v, kind, first_no: Number(v.first_no), last_no: Number(v.last_no), counterpart: v.counterpart || null, evidence_id: v.evidence_id || null, client_key: key });
  return (
    <Form name="entry" submit={C('units.saveEntry')} send={send} onDone={onDone} onCancel={onCancel}>
      <div className={grid}>
        <Select label={C('units.what')} value={kind} onChange={(e) => setKind(e.target.value)} options={KINDS.map((k) => [k, C(`units.kind.${k}`)])} />
        <Input type="number" name="first_no" required min={lot.first_no} max={lot.last_no} step="1" label={C('units.from')} /><Input type="number" name="last_no" required min={lot.first_no} max={lot.last_no} step="1" label={C('units.to')} />
        <Input type="date" name="effective_on" required min={lot.vintage_start} label={C('units.day')} />{kind === 'TRANSFERRED' && <Input name="counterpart" required maxLength={200} label={C('units.newHolder')} />}
        <Input name="registry_reference" required maxLength={120} label={C('units.entryRef')} /><Proof isDemo={isDemo} />
      </div>
      <Area name="reason" label={C('units.reason')} required minLength={3} />
    </Form>);
}
