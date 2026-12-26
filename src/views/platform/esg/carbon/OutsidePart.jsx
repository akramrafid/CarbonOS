'use client';

// Everything that concerns people and bodies outside the organisation. A frozen file goes out by hand; nothing is sent from here.
import { useState } from 'react';
import { esgSaveDownload, esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Panel, Select, useAction, useEsgData } from '../ui';
import { Area, Chip, Fact, FactList, Folded, Form, Quiet, RecordLine, Said, grid } from './parts';
import { CARBON, useCarbonTexts } from './texts';

export default function OutsidePart(props) {
  return <><Files {...props} /><People {...props} /><Statements {...props} /><References {...props} /></>;
}

function Files({ project: p, reload, can, me }) {
  const { C } = useCarbonTexts();
  const action = useAction();
  const over = ['WITHDRAWN', 'CLOSED'].includes(p.stage);
  return (
    <Panel title={C('outside.file')} description={C('outside.fileNote')}>
      {p.dossiers.length === 0 ? <Quiet>{C('outside.noFile')}</Quiet> : (
        <ul className="space-y-5">{p.dossiers.map((d) => (
          <li key={d.id} className="space-y-2" data-file={d.content_sha256}><p className="text-ui font-semibold text-fg-primary">{d.title}</p><p className="break-all font-mono text-caption text-fg-secondary">{d.content_sha256}</p>
            {(can.write || can.review) && <div className="flex flex-wrap gap-2">{['json', 'csv'].map((f) => <Button key={f} size="sm" disabled={action.busy} onClick={() => action.run(async () => { await esgSaveDownload(`${CARBON}/records/${d.id}/export?format=${f}`, `project-file.${f}`); return true; })}>{C(`outside.${f}`)}<span className="sr-only">: {d.title}</span></Button>)}</div>}
            <Dated record={d} {...{ can, me, reload }} /></li>))}</ul>)}
      <Notice error={action.error} />
      {can.write && !over && <Folded label={C('outside.freeze')} name="file">{(close) => <Form name="file" submit={C('outside.freeze')} onDone={() => { close(); reload(); }} send={(v) => esgSend('POST', `${CARBON}/projects/${p.id}/files`, { title: v.title })}><Input name="title" required maxLength={200} label={C('outside.fileTitle')} /></Form>}</Folded>}
    </Panel>);
}
const Dated = ({ record }) => { const { signed } = useCarbonTexts(); return <p className="text-caption text-fg-secondary">{signed(record)}</p>; };

export function Opinion({ opinion: o }) {
  const { C, day } = useCarbonTexts();
  return (
    <article className="space-y-2 border-l-2 border-border-strong pl-4" data-opinion={o.conclusion} aria-label={C('outside.opinion', { version: o.version })}>
      <p className="flex flex-wrap items-center gap-x-4 gap-y-1"><span className="text-ui font-semibold text-fg-primary">{C('outside.opinion', { version: o.version })}</span><Chip group="conclusion" value={o.conclusion} /><span className="text-caption text-fg-secondary">{o.reviewer_name}, {day(o.created_at)}, {C(o.intact ? 'outside.intact' : 'outside.damaged')}</span></p>
      <p className="max-w-prose whitespace-pre-line break-words text-ui text-fg-primary">{o.content.comment}</p>
      {o.content.findings.length > 0 && <div className="text-ui"><p className="font-medium text-fg-primary">{C('outside.findings')}</p><ul className="list-disc pl-5 text-fg-primary">{o.content.findings.map((f, i) => <li key={i} className="break-words">{f}</li>)}</ul></div>}
      <Quiet>{C('outside.signed', { org: o.content.signed_in_as_member_of })}</Quiet>
    </article>);
}

function People({ project: p, reload, can }) {
  const { C, day } = useCarbonTexts();
  const action = useAction();
  const [code, setCode] = useState(null);
  const [copied, setCopied] = useState(false);
  const invite = (v) => esgSend('POST', `${CARBON}/projects/${p.id}/invitations`, { dossier_id: v.dossier_id, reviewer_name: v.reviewer_name, reviewer_email: v.reviewer_email, days: Number(v.days) });
  return (
    <Panel title={C('outside.people')} description={C('outside.peopleNote')}>
      {code && <div className="space-y-2 border-l-2 border-status-info pl-4" role="status" data-invitation-code><Quiet>{C('outside.code')}</Quiet><p className="break-all font-mono text-ui text-fg-primary">{code}</p><Button size="sm" onClick={() => navigator.clipboard?.writeText(code).then(() => setCopied(true), () => {})}>{C(copied ? 'outside.copied' : 'outside.copy')}</Button></div>}
      {p.grants.length === 0 && <Quiet>{C('outside.noPeople')}</Quiet>}
      <ul className="space-y-6">{p.grants.map((g) => (
        <li key={g.id} className="space-y-3" data-grant={g.status}>
          <p className="flex flex-wrap items-center gap-x-4 gap-y-1"><span className="text-ui font-semibold text-fg-primary">{g.reviewer_name}</span><Chip group="grant" value={g.status} /><span className="text-caption text-fg-secondary">{g.title}, {C('outside.until', { day: day(g.expires_at) })}</span></p>
          {p.opinions.filter((o) => o.grant_id === g.id).map((o) => <Opinion key={o.id} opinion={o} />)}
          {can.admin && ['INVITED', 'ACTIVE'].includes(g.status) && <Button size="sm" variant="destructive" disabled={action.busy} onClick={async () => { if (await action.run(() => esgSend('POST', `${CARBON}/reviews/${g.id}/end`))) reload(); }}>{C('outside.end')}<span className="sr-only">: {g.reviewer_name}</span></Button>}
        </li>))}</ul>
      <Notice error={action.error} />
      {can.admin && p.dossiers.length > 0 && !['WITHDRAWN', 'CLOSED'].includes(p.stage) && (
        <Folded label={C('outside.invite')} name="invitation">{(close) => (
          <Form name="invitation" submit={C('outside.send')} send={invite} onDone={(g) => { setCode(g.token); setCopied(false); close(); reload(); }}>
            <div className={grid}><Select name="dossier_id" label={C('outside.chooseFile')} options={p.dossiers.map((d) => [d.id, d.title])} /><Input name="reviewer_name" required maxLength={200} label={C('outside.name')} /><Input type="email" name="reviewer_email" required maxLength={320} label={C('outside.email')} /><Input type="number" name="days" required min="1" max="90" defaultValue="30" label={C('outside.days')} /></div>
          </Form>)}</Folded>)}
    </Panel>);
}

function DocumentChoice() {
  const { C } = useCarbonTexts();
  const items = useEsgData(`${CARBON}/evidence-choices?source=DOCUMENT`).data?.items || [];
  return <Select name="evidence_id" key={items.length} required label={C('outside.document')} options={[['', C('outside.chooseDocument')], ...items.map((x) => [x.id, x.label])]} />;
}

function Statements({ project: p, reload, can, me }) {
  const { C, day } = useCarbonTexts();
  return (
    <Panel title={C('outside.statements')} description={C('outside.statementsNote')}>
      {p.demonstration ? <Said>{C('outside.example')}</Said> : p.statements.length === 0 && <Quiet>{C('outside.noStatement')}</Quiet>}
      <ul className="space-y-6">{p.statements.map((x) => (
        <li key={x.id} className="space-y-2" data-statement={x.content.type}><p className="text-ui font-semibold text-fg-primary">{C(`overview.${x.content.type}`)}: {C(`outside.${x.content.result}`)}</p>
          <FactList><Fact label={C('outside.body')}>{x.content.body}</Fact><Fact label={C('outside.accreditation')}>{x.content.accreditation}</Fact><Fact label={C('outside.day')}>{day(x.content.statement_date)}</Fact></FactList><RecordLine record={x} {...{ can, me, reload }} /></li>))}</ul>
      {can.write && !p.demonstration && (
        <Folded label={C('outside.addStatement')} name="statement">{(close) => (
          <Form name="statement" submit={C('outside.addStatement')} onDone={() => { close(); reload(); }} send={(v) => esgSend('POST', `${CARBON}/projects/${p.id}/statements`, { ...v, note: v.note || null })}>
            <div className={grid}><Select name="type" label={C('outside.type')} options={['VALIDATION', 'VERIFICATION'].map((x) => [x, C(`overview.${x}`)])} /><Select name="result" label={C('outside.result')} options={['POSITIVE', 'QUALIFIED', 'NEGATIVE'].map((x) => [x, C(`outside.${x}`)])} /><Input name="body" required maxLength={200} label={C('outside.body')} /><Input name="accreditation" required maxLength={200} label={C('outside.accreditation')} /><Input type="date" name="statement_date" required label={C('outside.day')} /><DocumentChoice /></div>
            <Area name="note" label={`${C('form.note')} (${C('optional')})`} />
          </Form>)}</Folded>)}
    </Panel>);
}

function References({ project: p, reload, can, me }) {
  const { C } = useCarbonTexts();
  if (p.demonstration) return null;
  return (
    <Panel title={C('outside.references')} description={C('outside.referencesNote')}>
      {p.references.length === 0 && <Quiet>{C('outside.noReference')}</Quiet>}
      <ul className="space-y-6">{p.references.map((x) => <li key={x.id} className="space-y-2" data-reference><p className="text-ui font-semibold text-fg-primary">{x.content.programme}: {x.content.reference}</p><Quiet>{C('outside.status')}: {x.content.status_on_document}</Quiet><RecordLine record={x} {...{ can, me, reload }} /></li>)}</ul>
      {can.write && (
        <Folded label={C('outside.addReference')} name="reference">{(close) => (
          <Form name="reference" submit={C('outside.addReference')} onDone={() => { close(); reload(); }} send={(v) => esgSend('POST', `${CARBON}/projects/${p.id}/references`, v)}>
            <div className={grid}><Input name="programme" required maxLength={80} label={C('outside.programme')} /><Input name="reference" required maxLength={120} label={C('outside.reference')} /><Input name="status_on_document" required maxLength={200} label={C('outside.status')} /><DocumentChoice /></div>
          </Form>)}</Folded>)}
    </Panel>);
}
