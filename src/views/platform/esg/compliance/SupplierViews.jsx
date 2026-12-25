'use client';

// The supplier network: who works with whom, invitations and consent, the request to a supplier, and the state of the
// value-chain data. Each side sees only its own relationships; there is no directory.
import { useState } from 'react';
import { Dialog } from '../../../../components/ui/Dialog';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { CATEGORIES_BN, serviceName } from '../../../../content/workspace/serviceNames';
import { esgGet, esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Select, Table, formatTonnes, formValues, useAction, useEsgData } from '../ui';
import { API, NETWORK, useComplianceTexts } from './texts';
import { Check, RowFields, RowList, StateChip, TextArea } from './parts';

const LEVELS = ['NOT_CHECKED', 'IDENTITY_CHECKED', 'EVIDENCE_CHECKED'];
export const BOUNDARIES = ['cradle_to_gate', 'gate_to_gate', 'activity_only'];

function Invite({ onDone }) {
  const { C } = useComplianceTexts();
  const action = useAction();
  const [token, setToken] = useState(null);
  const send = async (e) => {
    e.preventDefault();
    const made = await action.run(() => esgSend('POST', `${NETWORK}/invitations`, formValues(e.currentTarget)));
    if (made) { setToken(made); onDone(); }
  };
  return (
    <Panel title={C('invite.title')} description={C('invite.note')}>
      <form onSubmit={send} className="grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end" data-invite-form>
        <Input label={C('invite.name')} name="supplier_name" required minLength={2} maxLength={200} />
        <Input label={C('invite.email')} name="email" type="email" required />
        <Button type="submit" loading={action.busy}>{C('invite.send')}</Button>
      </form>
      <Notice error={action.error} />
      {token && <div role="status" className="space-y-2 border-l-2 border-status-warning py-1 pl-4"><p className="text-ui text-fg-primary">{C('invite.once', { name: token.supplier_name })}</p>
        <code data-invitation-code className="block break-all font-mono text-ui text-fg-primary">{token.token}</code></div>}
    </Panel>);
}

function Accept({ onDone }) {
  const { C, word, language } = useComplianceTexts();
  const action = useAction();
  const [token, setToken] = useState('');
  const [offer, setOffer] = useState(null);
  const look = async (e) => { e.preventDefault(); setOffer(await action.run(() => esgSend('POST', `${NETWORK}/invitations/preview`, { token: token.trim() })) || null); };
  const answer = async (accept) => {
    if (await action.run(() => esgSend('POST', `${NETWORK}/invitations/answer`, { token: token.trim(), accept, consent_version: accept ? offer.consent_version : null }), C(accept ? 'accept.done' : 'accept.declined'))) { setOffer(null); setToken(''); onDone(); }
  };
  return (
    <Panel title={C('accept.title')} description={C('accept.note')}>
      <form onSubmit={look} className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end" data-accept-form>
        <Input label={C('accept.code')} value={token} onChange={(e) => { setToken(e.target.value); setOffer(null); }} required autoComplete="off" />
        <Button type="submit" loading={action.busy && !offer}>{C('accept.look')}</Button>
      </form>
      {offer && (
        <div className="space-y-3 border-t border-border-subtle pt-4" data-consent>
          <p className="text-ui font-semibold text-fg-primary">{C('accept.from', { buyer: offer.buyer_name, date: formatMoment(offer.expires_at, language) })}</p>
          <p className="max-w-prose text-ui text-fg-secondary">{word(offer.consent)}</p>
          <div className="flex flex-wrap gap-2"><Button loading={action.busy} onClick={() => answer(true)}>{C('accept.yes')}</Button><Button disabled={action.busy} onClick={() => answer(false)}>{C('accept.no')}</Button></div>
        </div>)}
      <Notice error={action.error} message={action.message} />
    </Panel>);
}

function LinkDialog({ kind, link, onClose, onDone }) {
  const { C } = useComplianceTexts();
  const action = useAction();
  const save = async (e) => {
    e.preventDefault();
    if (await action.run(() => esgSend('POST', `${NETWORK}/links/${link.id}/${kind}`, formValues(e.currentTarget)))) onDone();
  };
  const other = link.side === 'buyer' ? link.supplier_name : link.buyer_name;
  return (
    <Dialog title={C(`${kind}.title`, { name: other })} onClose={onClose}>
      <form onSubmit={save} className="space-y-4">
        <p className="text-ui text-fg-secondary">{C(`${kind}.${kind === 'end' ? link.side : 'note'}`)}</p>
        {kind === 'verification' && <Select label={C('verification.level')} name="level" defaultValue={link.verification} options={LEVELS.map((l) => [l, C(`level.${l}`)])} />}
        <TextArea label={C(`${kind}.reason`)} name={kind === 'end' ? 'reason' : 'note'} required minLength={3} rows={3} />
        <Notice error={action.error} />
        <Button type="submit" variant={kind === 'end' ? 'destructive' : 'secondary'} loading={action.busy}>{C(`${kind}.save`)}</Button>
      </form>
    </Dialog>);
}

const ITEM = { code: '', label: '', unit: 'kg', category: 'cat_1_purchased_goods', required: true };

function RequestDialog({ link, periods, period, isDemo, onClose, onDone }) {
  const { C, language } = useComplianceTexts();
  const action = useAction();
  const [form, setForm] = useState({ period_id: period || periods[0]?.id || '', boundary: 'cradle_to_gate' });
  const [items, setItems] = useState([{ ...ITEM }]);
  const quality = useEsgData(form.period_id ? `${API}/scope3-quality?period_id=${form.period_id}` : null);
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));
  const example = async () => {
    const e = await action.run(() => esgGet(`${API}/demo-examples`));
    if (e) { setForm((f) => ({ ...f, title: e.request.title, boundary: e.request.boundary, message: e.request.message })); setItems(e.request.items); }
  };
  const save = async (e) => {
    e.preventDefault();
    const body = { ...form, due_date: form.due_date || null, message: form.message || null, items: items.map((i, n) => ({ ...i, code: i.code || `item_${n + 1}`, category: i.category || null, required: Boolean(i.required) })) };
    const made = await action.run(() => esgSend('POST', `${NETWORK}/links/${link.id}/requests`, body));
    if (made) onDone(made);
  };
  const fields = [{ key: 'label', label: 'what' }, { key: 'unit' }, { key: 'category', options: [['', '—'], ...(quality.data?.categories || []).map((c) => [c.key, serviceName(CATEGORIES_BN, c.key, c.name, language)])] }, { key: 'required', type: 'check' }];
  return (
    <Dialog title={C('request.new', { name: link.supplier_name })} onClose={onClose} side="right">
      <form onSubmit={save} className="space-y-4" data-request-form>
        <p className="text-ui text-fg-secondary">{C('request.newNote')}</p>
        {isDemo && <Button size="sm" onClick={example}>{C('example')}</Button>}
        <Input label={C('request.name')} value={form.title || ''} onChange={set('title')} required minLength={3} maxLength={200} />
        <div className="grid gap-3 sm:grid-cols-2">
          <Select label={C('period')} value={form.period_id} onChange={set('period_id')} options={periods.map((p) => [p.id, p.name])} />
          <Select label={C('boundary.title')} value={form.boundary} onChange={set('boundary')} options={BOUNDARIES.map((b) => [b, C(`boundary.${b}`)])} />
          <Input label={C('request.due')} type="date" value={form.due_date || ''} onChange={set('due_date')} />
        </div>
        <TextArea label={C('request.message')} value={form.message || ''} onChange={set('message')} rows={3} />
        <RowList title={C('request.item')} items={items} blank={ITEM} name="label" onChange={setItems}>{(row, change) => <RowFields fields={fields} value={row} onChange={change} />}</RowList>
        <Notice error={action.error} />
        <Button type="submit" variant="primary" loading={action.busy} disabled={!items.length || items.some((i) => !i.label || !i.unit)}>{C('request.send')}</Button>
      </form>
    </Dialog>);
}

export function NetworkView({ can, periods, period, isDemo, open }) {
  const { C, language } = useComplianceTexts();
  const state = useEsgData(NETWORK);
  const [dialog, setDialog] = useState(null); // [kind, link]
  const done = () => { setDialog(null); state.reload(); };
  const table = (side, rows) => (
    <Table caption={C('asTable', { what: C(`network.${side}`) })} rows={rows} rowProps={(l) => ({ 'data-link': l.id, 'data-link-status': l.status })} columns={[
      { key: 'name', label: C(side === 'buyers' ? 'network.buyer' : 'network.supplier'), render: (l) => <><span className="font-medium">{side === 'buyers' ? l.buyer_name : l.supplier_name}</span>{l.supplier_email && <span className="block text-caption text-fg-secondary">{l.supplier_email}</span>}</> },
      { key: 'status', label: C('state.title'), render: (l) => <><StateChip value={l.expired ? 'INVITATION_EXPIRED' : l.status} />{l.ended_reason && <span className="block max-w-xs text-caption text-fg-secondary">{l.ended_reason}</span>}</> },
      { key: 'since', label: C('network.since'), render: (l) => formatMoment(l.accepted_at || l.invited_at, language) },
      { key: 'verification', label: C('verification.level'), render: (l) => <div className="max-w-[14rem]">{C(`level.${l.verification}`)}{l.verification_note && <span className="block text-caption text-fg-secondary">{l.verification_note}</span>}</div> },
      { key: 'do', label: C('versions.actions'), hideLabel: true, render: (l) => (
        <div className="flex flex-wrap justify-end gap-2">
          {l.status === 'ACTIVE' && l.side === 'buyer' && can.write && periods.length > 0 && <Button size="sm" onClick={() => setDialog(['request', l])}>{C('network.ask')}<span className="sr-only">: {l.supplier_name}</span></Button>}
          {l.status === 'ACTIVE' && l.side === 'buyer' && can.review && <Button size="sm" onClick={() => setDialog(['verification', l])}>{C('network.check')}<span className="sr-only">: {l.supplier_name}</span></Button>}
          {['ACTIVE', 'INVITED'].includes(l.status) && can.admin && <Button size="sm" variant="ghost" onClick={() => setDialog(['end', l])}>{C('network.end')}<span className="sr-only">: {l.side === 'buyer' ? l.supplier_name : l.buyer_name}</span></Button>}
        </div>) }]} />);
  return (
    <div className="space-y-8">
      <Panel title={C('network.title')} description={C('network.note')}>
        <Loading state={state} tall>
          {state.data && <div className="space-y-6">
            {state.data.suppliers.length > 0 && table('suppliers', state.data.suppliers)}
            {state.data.buyers.length > 0 && table('buyers', state.data.buyers)}
            {!state.data.suppliers.length && !state.data.buyers.length && <p className="text-ui text-fg-secondary">{C('network.none')}</p>}
          </div>}
        </Loading>
        <p className="max-w-prose text-ui text-fg-secondary">{C('network.levels')}</p>
      </Panel>
      {can.admin && <Invite onDone={state.reload} />}
      {can.admin && <Accept onDone={state.reload} />}
      {dialog && dialog[0] !== 'request' && <LinkDialog kind={dialog[0]} link={dialog[1]} onClose={() => setDialog(null)} onDone={done} />}
      {dialog?.[0] === 'request' && <RequestDialog link={dialog[1]} periods={periods} period={period} isDemo={isDemo} onClose={() => setDialog(null)} onDone={(made) => open('requests', { request: made.id })} />}
    </div>);
}

export function Scope3View({ period, open }) {
  const { C, t, code, language } = useComplianceTexts();
  const state = useEsgData(period ? `${API}/scope3-quality?period_id=${period}` : null);
  const [all, setAll] = useState(false);
  if (!period) return <Panel title={C('scope3.title')}><p className="text-ui text-fg-secondary">{C('noPeriod')}</p></Panel>;
  const d = state.data;
  const category = (key) => serviceName(CATEGORIES_BN, key, d.categories.find((c) => c.key === key)?.name || key, language);
  return (
    <Loading state={state} tall>
      {d && <div className="space-y-8">
        <Panel title={C('scope3.title')} description={C('scope3.note')}>
          {d.records.length ? <Table caption={C('asTable', { what: C('scope3.title') })} tall rows={d.records} rowProps={(r) => ({ 'data-scope3': r.id, 'data-from-supplier': r.from_supplier })} columns={[
            { key: 'description', label: C('scope3.record'), render: (r) => <div className="max-w-sm"><span className="font-medium">{r.description}</span><span className="block text-caption text-fg-secondary">{category(r.category)}{r.supplier && `. ${r.supplier}`}</span></div> },
            { key: 'method', label: C('scope3.method'), render: (r) => code('method', r.method) }, { key: 'status', label: C('state.title'), render: (r) => t(`workspace.status.${r.status}`, r.status) },
            { key: 'emissions_kg', label: C('scope3.emissions'), align: 'right', render: (r) => <span className="tabular-nums">{formatTonnes(r.emissions_kg)}</span> },
            { key: 'remarks', label: C('scope3.remarks'), render: (r) => <ul className="max-w-xs text-fg-secondary">{r.remarks.length ? r.remarks.map((x) => <li key={x}>{C(`remark.${x}`)}</li>) : <li>{C('scope3.clear')}</li>}</ul> }]} />
            : <p className="text-ui text-fg-secondary">{C('scope3.none')}</p>}
        </Panel>
        <Panel title={C('scope3.answers')} description={C('scope3.answersNote')}>
          {d.answers.length ? <Table caption={C('asTable', { what: C('scope3.answers') })} rowKey="request_id" rows={d.answers} columns={[
            { key: 'title', label: C('request.name'), render: (a) => <><span className="font-medium">{a.title}</span><span className="block text-caption text-fg-secondary">{a.supplier}</span></> },
            { key: 'lines', label: C('scope3.lines'), align: 'right', render: (a) => (a.hidden ? C('confidentialShort') : a.quality.lines) },
            { key: 'blocked', label: C('scope3.blocked'), align: 'right', render: (a) => a.quality?.blocked ?? '—' }, { key: 'with', label: C('scope3.withRemarks'), align: 'right', render: (a) => a.quality?.with_remarks ?? '—' },
            { key: 'open', label: C('versions.actions'), hideLabel: true, align: 'right', render: (a) => <Button size="sm" onClick={() => open('requests', { request: a.request_id })}>{C('open')}<span className="sr-only">: {a.title}</span></Button> }]} />
            : <p className="text-ui text-fg-secondary">{C('scope3.noAnswers')}</p>}
        </Panel>
        <Panel title={C('scope3.categories')} description={C('scope3.categoriesNote')} actions={<Check label={C('scope3.showAll')} checked={all} onChange={(e) => setAll(e.target.checked)} />}>
          <Table caption={C('asTable', { what: C('scope3.categories') })} narrow rowKey="key" rows={d.categories.filter((c) => all || c.records)} columns={[{ key: 'key', label: C('scope3.category'), render: (c) => category(c.key) }, { key: 'records', label: C('scope3.records'), align: 'right' },
            { key: 'recorded', label: C('state.title'), render: (c) => <StatusChip tone={c.recorded ? 'info' : 'neutral'}>{C(c.recorded ? 'scope3.approved' : 'scope3.notRecorded')}</StatusChip> }]} />
        </Panel>
      </div>}
    </Loading>);
}
