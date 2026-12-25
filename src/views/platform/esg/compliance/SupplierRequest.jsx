'use client';

// One request, seen by the side that asked or the side that was asked. The findings are the service's; a person decides.
import { useMemo, useState } from 'react';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { esgGet, esgSaveDownload, esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Loading, Notice, Panel, Select, Table, formValues, formatQuantity, personName, useAction, useEsgData } from '../ui';
import { API, NETWORK, useComplianceTexts } from './texts';
import { Check, RowFields, RowList, StateChip, TextArea } from './parts';
import { BOUNDARIES } from './SupplierViews';

const DECISIONS = ['ACCEPTED', 'MORE_EVIDENCE', 'INCOMPLETE', 'REJECTED'];

export function RequestsView({ me, can, isDemo, opened, setOpened }) {
  const { C } = useComplianceTexts();
  const state = useEsgData(`${NETWORK}/requests`);
  if (opened) return <RequestDetail key={opened} id={opened} me={me} can={can} isDemo={isDemo} onBack={() => { setOpened(''); state.reload(); }} />;
  const d = state.data;
  const table = (side) => (
    <Table caption={C('asTable', { what: C(`request.${side}`) })} rows={d[side]} rowProps={(r) => ({ 'data-request': r.id })} columns={[
      { key: 'title', label: C('request.name'), render: (r) => <div className="max-w-sm"><span className="font-medium">{r.title}</span><span className="block text-caption text-fg-secondary">{side === 'sent' ? r.supplier_name : r.buyer_name}</span></div> },
      { key: 'period', label: C('period'), render: (r) => `${r.period_start} – ${r.period_end}` }, { key: 'items', label: C('request.items'), align: 'right', render: (r) => r.items.length },
      { key: 'due_date', label: C('request.due'), render: (r) => <>{r.due_date || '—'}{r.overdue && <StatusChip tone="danger">{C('request.overdue')}</StatusChip>}</> },
      { key: 'status', label: C('state.title'), render: (r) => <StateChip value={r.status} /> },
      { key: 'open', label: C('versions.actions'), hideLabel: true, align: 'right', render: (r) => <Button size="sm" onClick={() => setOpened(r.id)}>{C('open')}<span className="sr-only">: {r.title}</span></Button> }]} />);
  return (
    <Panel title={C('request.title')} description={C('request.note')}>
      <Loading state={state} tall>
        {d && <div className="space-y-6">
          {['sent', 'received'].map((side) => d[side].length > 0 && <section key={side} className="space-y-3"><h3 className="text-base font-semibold text-fg-primary">{C(`request.${side}`)}</h3>{table(side)}</section>)}
          {!d.sent.length && !d.received.length && <p className="text-ui text-fg-secondary">{C('request.none')}</p>}
        </div>}
      </Loading>
    </Panel>);
}

function Lines({ lines, items, documents, findings = [], extra }) {
  const { C, code } = useComplianceTexts();
  const name = Object.fromEntries(items.map((i) => [i.code, i.label]));
  const files = Object.fromEntries(documents.map((d) => [d.document_id, d.filename]));
  return (
    <Table caption={C('asTable', { what: C('answer.lines') })} rowKey="n" rows={lines.map((l, i) => ({ ...l, n: i + 1 }))} rowProps={(l) => ({ 'data-line': l.n })} columns={[
      { key: 'item', label: C('request.item'), render: (l) => <div className="max-w-xs"><span className="font-medium">{name[l.item] || l.item}</span><span className="block text-caption text-fg-secondary">{[l.product, l.facility].filter(Boolean).join(', ')}</span></div> },
      { key: 'amount', label: C('form.amount'), align: 'right', render: (l) => <span className="tabular-nums">{l.amount == null ? '—' : `${formatQuantity(l.amount)} ${l.unit || ''}`}</span> },
      { key: 'emissions_kg', label: C('form.emissions_kg'), align: 'right', render: (l) => <span className="tabular-nums">{l.emissions_kg == null ? '—' : formatQuantity(l.emissions_kg)}</span> },
      { key: 'basis', label: C('answer.basis'), render: (l) => <div className="max-w-xs text-fg-secondary"><span className="block">{l.period_start} – {l.period_end}</span><span className="block">{l.boundary && C(`boundary.${l.boundary}`)}{l.verification && `. ${C(`option.${l.verification}`)}`}</span><span className="block">{l.methodology}</span><span className="block text-caption">{l.documents.map((d) => files[d] || C('answer.closedFile')).join(', ')}</span></div> },
      { key: 'findings', label: C('answer.findings'), render: (l) => <ul className="max-w-xs space-y-1">{findings.filter((f) => f.line === l.n).map((f) => <li key={f.code} data-finding={f.code}><StatusChip tone={f.blocking ? 'danger' : 'waiting'} className="!whitespace-normal">{code('finding', f.code)}</StatusChip></li>)}</ul> },
      ...(extra ? [{ key: 'extra', label: C('versions.actions'), hideLabel: true, align: 'right', render: (l) => extra(l) }] : [])]} />);
}

function Documents({ d, can, onChanged }) {
  const { C } = useComplianceTexts();
  const action = useAction();
  const supplier = d.side === 'supplier';
  const mine = useEsgData(supplier && can.admin ? '/api/esg/evidence-documents?limit=100' : null);
  const active = new Set(d.documents.filter((x) => !x.revoked_at).map((x) => x.document_id));
  const free = (mine.data?.items || []).filter((x) => !active.has(x.id));
  const share = async (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    if (await action.run(() => esgSend('POST', `${NETWORK}/shares`, { link_id: d.request.link_id, document_id: f.get('document_id'), confidential: f.has('confidential') }), C('share.done'))) onChanged();
  };
  const show = (s) => action.run(() => esgSaveDownload(`${NETWORK}/shares/${s.id}/file`, s.filename));
  return (
    <Panel title={C('share.title')} description={C(supplier ? 'share.noteSupplier' : 'share.noteBuyer')}>
      {d.documents.length ? <Table caption={C('asTable', { what: C('share.title') })} rows={d.documents} rowProps={(s) => ({ 'data-share': s.id })} columns={[
        { key: 'filename', label: C('share.file'), render: (s) => <div className="max-w-sm break-words"><span className="font-medium">{s.hidden ? C('answer.closedFile') : s.filename}</span>{s.sha256 && <span className="block break-all font-mono text-caption text-fg-secondary">{s.sha256.slice(0, 16)}</span>}</div> },
        { key: 'period', label: C('period'), render: (s) => (s.period_start ? `${s.period_start} – ${s.period_end}` : '—') },
        { key: 'state', label: C('state.title'), render: (s) => <>{C(s.revoked_at ? 'share.revoked' : s.confidential ? 'share.confidentialState' : 'share.open')}{!s.hidden && s.scan_status !== 'CLEAN' && <span className="block text-caption text-fg-secondary">{C('share.notScanned')}</span>}</> },
        { key: 'do', label: C('versions.actions'), hideLabel: true, align: 'right', render: (s) => !s.hidden && !s.revoked_at && (supplier
          ? can.admin && <Button size="sm" disabled={action.busy} onClick={async () => { if (await action.run(() => esgSend('POST', `${NETWORK}/shares/${s.id}/revoke`))) onChanged(); }}>{C('share.stop')}<span className="sr-only">: {s.filename}</span></Button>
          : <Button size="sm" disabled={action.busy} onClick={() => show(s)}>{C('share.get')}<span className="sr-only">: {s.filename}</span></Button>) }]} />
        : <p className="text-ui text-fg-secondary">{C('share.none')}</p>}
      {supplier && can.admin && free.length > 0 && (
        <form onSubmit={share} className="grid gap-3 sm:grid-cols-[1fr_auto_auto] sm:items-end" data-share-form>
          <Select label={C('share.choose')} name="document_id" options={free.map((x) => [x.id, x.filename])} />
          <Check name="confidential" label={C('share.confidential')} />
          <Button type="submit" loading={action.busy}>{C('share.send')}</Button>
        </form>)}
      <Notice error={action.error} message={action.message} />
    </Panel>);
}

function AnswerForm({ d, can, isDemo, onChanged }) {
  const { C } = useComplianceTexts();
  const action = useAction();
  const items = d.request.items;
  const blank = useMemo(() => ({ item: items[0].code, facility: '', product: '', amount: null, unit: items[0].unit, period_start: d.request.period_start, period_end: d.request.period_end, boundary: d.request.boundary,
    emissions_kg: null, methodology: '', factor_source: '', uncertainty_pct: null, verification: 'self_declared', data_quality: 'calculated', shared_site: false, allocation_basis: null, allocation_share_pct: null, joint_ownership: false, ownership_share_pct: null, documents: [] }), [items, d.request]);
  const start = d.draft?.content || d.versions.at(-1)?.content;
  const [lines, setLines] = useState(start?.lines || [blank]);
  const [note, setNote] = useState(start?.note || '');
  const [confidential, setConfidential] = useState(false);
  const files = d.documents.filter((x) => !x.revoked_at);
  const options = (list) => list.map((x) => [x, C(`option.${x}`)]);
  const fields = [
    { key: 'item', options: items.map((i) => [i.code, i.label]) }, { key: 'facility' }, { key: 'product' }, { key: 'amount', type: 'number' }, { key: 'unit' }, { key: 'emissions_kg', type: 'number' },
    { key: 'period_start', type: 'date' }, { key: 'period_end', type: 'date' }, { key: 'boundary', options: BOUNDARIES.map((b) => [b, C(`boundary.${b}`)]) },
    { key: 'methodology' }, { key: 'factor_source' }, { key: 'uncertainty_pct', type: 'number' }, { key: 'verification', options: options(['self_declared', 'third_party']) }, { key: 'data_quality', options: options(['measured', 'calculated', 'estimated']) },
    { key: 'shared_site', type: 'check' }, { key: 'allocation_basis', when: (l) => l.shared_site }, { key: 'allocation_share_pct', type: 'number', when: (l) => l.shared_site },
    { key: 'joint_ownership', type: 'check' }, { key: 'ownership_share_pct', type: 'number', when: (l) => l.joint_ownership }];
  const content = { lines: lines.map((l) => ({ ...l, unit: l.unit || null, methodology: l.methodology || null, factor_source: l.factor_source || null, product: l.product || null, facility: l.facility || null })), note: note || null };
  // The same content sent twice is one version: the key belongs to the content, not to the click.
  const sent = JSON.stringify([content, confidential]);
  const key = useMemo(() => ({ of: sent, id: crypto.randomUUID() }), [sent]);
  const example = async () => {
    const e = await action.run(() => esgGet(`${API}/demo-examples`));
    if (e) { setNote(e.answer.note); setLines(e.answer.lines.map(({ document: file, ...l }) => ({ ...blank, ...l, documents: files.filter((x) => x.filename === file).map((x) => x.document_id) }))); }
  };
  const saveDraft = async () => { if (await action.run(() => esgSend('PUT', `${NETWORK}/requests/${d.request.id}/draft`, { content, base_version: d.draft?.version || null }), C('answer.saved'))) onChanged(); };
  const submit = async () => { if (await action.run(() => esgSend('POST', `${NETWORK}/requests/${d.request.id}/submissions`, { content, confidential, idempotency_key: key.id }), C('answer.sent'))) onChanged(); };
  return (
    <Panel title={C('answer.prepare')} description={C('answer.prepareNote', { buyer: d.request.buyer_name })} actions={isDemo && <Button size="sm" onClick={example}>{C('example')}</Button>}>
      <form onSubmit={(e) => { e.preventDefault(); submit(); }} className="space-y-5" data-answer-form>
        <RowList title={C('answer.line')} items={lines} blank={blank} name="product" onChange={setLines}>
          {(row, change) => <>
            <RowFields fields={fields} value={row} onChange={change} />
            {files.length > 0 && <fieldset><legend className="text-caption font-medium text-fg-secondary">{C('answer.evidence')}</legend>{files.map((x) => <Check key={x.id} label={x.filename} checked={row.documents.includes(x.document_id)} onChange={(e) => change({ ...row, documents: e.target.checked ? [...row.documents, x.document_id] : row.documents.filter((y) => y !== x.document_id) })} />)}</fieldset>}
          </>}
        </RowList>
        <TextArea label={C('answer.note')} rows={2} value={note} onChange={(e) => setNote(e.target.value)} />
        <Check label={C('answer.confidential')} checked={confidential} onChange={(e) => setConfidential(e.target.checked)} />
        <Notice error={action.error} message={action.message} />
        <div className="flex flex-wrap gap-2"><Button onClick={saveDraft} disabled={action.busy}>{C('answer.save')}</Button>{can.admin ? <Button type="submit" variant="primary" loading={action.busy} disabled={!lines.length}>{C('answer.send')}</Button> : <p className="self-center text-ui text-fg-secondary">{C('answer.adminSends')}</p>}</div>
      </form>
    </Panel>);
}

function Decide({ version, me, d, onChanged }) {
  const { C } = useComplianceTexts();
  const action = useAction();
  const blocked = version.findings.some((f) => f.blocking);
  if (d.request.created_by === me) return <p className="text-ui text-fg-secondary">{C('decide.notYou')}</p>;
  const send = async (e) => { e.preventDefault(); if (await action.run(() => esgSend('POST', `${NETWORK}/submissions/${version.id}/decision`, formValues(e.currentTarget)))) onChanged(); };
  return (
    <form onSubmit={send} className="grid gap-3 border-t border-border-subtle pt-4 sm:max-w-lg" data-decision-form>
      <p className="text-ui text-fg-secondary">{C(blocked ? 'decide.blocked' : 'decide.note')}</p>
      <Select label={C('review.decision')} name="decision" options={DECISIONS.filter((x) => !blocked || x !== 'ACCEPTED').map((x) => [x, C(`state.${x}`)])} />
      <TextArea label={C('review.comment')} name="comment" required minLength={3} rows={3} />
      <Notice error={action.error} />
      <Button type="submit" className="w-fit" loading={action.busy}>{C('decide.send')}</Button>
    </form>);
}

function RequestDetail({ id, me, can, isDemo, onBack }) {
  const { C, t, code, language } = useComplianceTexts();
  const state = useEsgData(`${NETWORK}/requests/${id}`);
  const action = useAction();
  const d = state.data;
  const newest = d?.versions.at(-1);
  const decided = (v) => d.decisions.find((x) => x.submission_id === v.id);
  const propose = (decision, line) => async () => { if (await action.run(() => esgSend('POST', `${NETWORK}/decisions/${decision.id}/scope3`, { line }), C('propose.done'))) state.reload(); };
  return (
    <div className="space-y-8" data-request-detail={id}>
      <Button size="sm" variant="ghost" onClick={onBack}>{C('request.back')}</Button>
      <Loading state={state} tall>
        {d && <>
          <Panel title={d.request.title} description={d.request.message} actions={<StateChip value={d.status} />}>
            <FactList>
              <Fact label={C('network.supplier')}>{d.request.supplier_name}</Fact><Fact label={C('network.buyer')}>{d.request.buyer_name}</Fact>
              <Fact label={C('period')}>{d.request.period_start} – {d.request.period_end}</Fact><Fact label={C('boundary.title')}>{C(`boundary.${d.request.boundary}`)}</Fact><Fact label={C('request.due')}>{d.request.due_date}</Fact>
              <Fact label={C('request.items')} wide><ul>{d.request.items.map((i) => <li key={i.code}>{i.label} ({i.unit}){i.required && `, ${C('request.needed')}`}</li>)}</ul></Fact>
            </FactList>
          </Panel>
          <Notice error={action.error} message={action.message} />
          <Documents d={d} can={can} onChanged={state.reload} />
          {[...d.versions].reverse().map((v) => {
            const decision = decided(v);
            return (
              <Panel key={v.id} title={C('answer.version', { n: v.version })} description={C('answer.received', { when: formatMoment(v.created_at, language) })} actions={v.confidential && <StatusChip tone="waiting">{C('confidentialShort')}</StatusChip>}>
                {v.hidden ? <p className="text-ui text-fg-secondary">{C('answer.hidden')}</p> : <>
                  <Lines lines={v.content.lines} items={d.request.items} documents={d.documents} findings={v.findings} extra={d.side === 'buyer' && decision?.decision === 'ACCEPTED' && can.write ? (l) => (decision.scope3?.[l.n]
                    ? <span className="text-ui text-fg-secondary" data-proposed={l.n}>{C('propose.made')}</span> : <Button size="sm" disabled={action.busy} onClick={propose(decision, l.n)}>{C('propose.button')}<span className="sr-only">: {C('answer.line')} {l.n}</span></Button>) : null} />
                  {v.findings.some((f) => !f.line) && <ul className="space-y-1">{v.findings.filter((f) => !f.line).map((f, i) => <li key={i} data-finding={f.code}><StatusChip tone={f.blocking ? 'danger' : 'waiting'} className="!whitespace-normal">{code('finding', f.code)}</StatusChip></li>)}</ul>}
                  {v.content.note && <p className="whitespace-pre-wrap text-ui text-fg-secondary">{v.content.note}</p>}
                </>}
                {decision && <div className="border-l-2 border-border-strong py-1 pl-4 text-ui" data-decision={decision.decision}><p className="font-semibold text-fg-primary">{C(`state.${decision.decision}`)}{decision.decided_by && `, ${personName(decision.decided_by, t)}`}, {formatMoment(decision.decided_at, language)}</p>{!decision.hidden && <p className="text-fg-secondary">{decision.comment}</p>}</div>}
                {!decision && !v.hidden && d.side === 'buyer' && can.review && v === newest && <Decide version={v} me={me} d={d} onChanged={state.reload} />}
              </Panel>);
          })}
          {d.side === 'buyer' && !d.versions.length && d.decisions.map((x) => <Panel key={x.id} title={C('answer.version', { n: x.submission_version })}><p className="text-ui text-fg-secondary">{C('answer.ended')}</p>{x.accepted && <Lines lines={x.accepted} items={d.request.items} documents={[]} findings={x.findings} />}</Panel>)}
          {d.side === 'buyer' && !d.versions.length && !d.decisions.length && <p className="text-ui text-fg-secondary">{C('answer.waiting')}</p>}
          {d.side === 'supplier' && can.write && !['ACCEPTED', 'SUBMITTED'].includes(d.status) && <AnswerForm key={`${d.draft?.version}-${newest?.version}`} d={d} can={can} isDemo={isDemo} onChanged={state.reload} />}
        </>}
      </Loading>
    </div>);
}
