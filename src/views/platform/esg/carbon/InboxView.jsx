'use client';

// The side of the reviewer: answer an invitation, read one frozen file of another organisation, and sign an opinion about it.
import { useState } from 'react';
import { EmptyState } from '../../../../components/ui/States';
import { esgSaveDownload, esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, Table, useAction, useEsgData } from '../ui';
import { Area, Chip, Fact, FactList, Findings, Fit, Form, Quiet, Said, Tag } from './parts';
import { Opinion } from './OutsidePart';
import { CARBON, useCarbonTexts } from './texts';

export default function InboxView({ can }) {
  const { C, day } = useCarbonTexts();
  const state = useEsgData(`${CARBON}/reviews`);
  const action = useAction();
  const [token, setToken] = useState('');
  const [seen, setSeen] = useState(null);
  const [open, setOpen] = useState(null);
  const answer = async (accept) => { if (await action.run(() => esgSend('POST', `${CARBON}/reviews/answer`, { token, accept }))) { setSeen(null); setToken(''); state.reload(); } };
  const end = async (id) => { if (await action.run(() => esgSend('POST', `${CARBON}/reviews/${id}/end`))) state.reload(); };
  const items = state.data?.items || [];
  if (open) return <File id={open} onClose={() => { setOpen(null); state.reload(); }} />;
  return (
    <Panel title={C('inbox.title')} description={C('inbox.note')}>
      {can.admin ? (seen ? (
        <div className="max-w-prose space-y-3 border-l-2 border-accent pl-4" data-invitation><p className="text-ui text-fg-primary">{C('inbox.from', { owner: seen.owner_name, name: seen.reviewer_name, title: seen.title, day: day(seen.expires_at) })}</p>
          <div className="flex flex-wrap gap-3"><Button variant="primary" disabled={action.busy} onClick={() => answer(true)}>{C('inbox.accept')}</Button><Button disabled={action.busy} onClick={() => answer(false)}>{C('inbox.decline')}</Button></div></div>
      ) : <div className="max-w-prose"><Form name="code" submit={C('inbox.look')} primary={false} onDone={setSeen} send={() => esgSend('POST', `${CARBON}/reviews/preview`, { token })}><Input label={C('inbox.code')} required minLength={20} maxLength={100} value={token} autoComplete="off" onChange={(e) => setToken(e.target.value.trim())} /></Form></div>)
        : <Quiet>{C('inbox.needAdmin')}</Quiet>}
      <Notice error={action.error} />
      <Loading state={{ ...state, data: state.data && {} }}>{items.length === 0 ? <EmptyState title={C('inbox.none')} /> : (
        <ul className="space-y-8">{items.map((g) => (
          <li key={g.id} className="space-y-3" data-given={g.status}>
            <p className="flex flex-wrap items-center gap-x-4 gap-y-1"><span className="text-ui font-semibold text-fg-primary">{g.title}</span>{g.data_origin === 'FICTIONAL_DEMONSTRATION' && <Tag data-example>{C('example')}</Tag>}<Chip group="grant" value={g.status} /><span className="text-caption text-fg-secondary">{g.owner_name}, {C('outside.until', { day: day(g.expires_at) })}</span></p>
            {g.opinions.map((o) => <Opinion key={o.id} opinion={o} />)}
            {!g.open ? <Quiet>{C('inbox.ended')}</Quiet> : <div className="flex flex-wrap gap-3">{can.review ? <Button onClick={() => setOpen(g.id)}>{C('inbox.open')}<span className="sr-only">: {g.title}</span></Button> : <Quiet>{C('inbox.needReview')}</Quiet>}{can.admin && <Button variant="ghost" disabled={action.busy} onClick={() => end(g.id)}>{C('outside.end')}</Button>}</div>}
          </li>))}</ul>)}</Loading>
    </Panel>);
}

function File({ id, onClose }) {
  const { C, code, day } = useCarbonTexts();
  const state = useEsgData(`${CARBON}/reviews/${id}`);
  const action = useAction();
  const [said, setSaid] = useState(null);
  const f = state.data;
  const c = f?.content;
  const gap = (g) => (/^METHOD_/.test(g) ? C('gap.method', { verdict: code('verdict', g.slice(7)) }) : /^RISK_.*_NOT_ASSESSED$/.test(g) ? C('gap.risk', { risk: code('risk.kind', g.slice(5, -13)) }) : code('gap', g) === g ? code('block', g) : code('gap', g));
  const send = (v) => esgSend('POST', `${CARBON}/reviews/${id}/opinion`, { dossier_sha256: f.content_sha256, conclusion: v.conclusion, comment: v.comment, findings: (v.findings || '').split('\n').map((x) => x.trim()).filter(Boolean), conflict: v.conflict === 'yes', interest: v.interest });
  return (
    <div className="space-y-6">
      <Button variant="link" onClick={onClose}>{C('inbox.title')}</Button>
      <Loading state={state}>{f && (
        <div className="space-y-8" data-given-file={f.content_sha256}>
          <Panel title={f.title}>
            {c.demonstration && <p className="flex flex-wrap items-center gap-3 text-ui text-fg-secondary"><Tag data-example>{C('example')}</Tag>{C('demo')}</p>}
            <FactList><Fact label={C('form.name')}>{c.records.find((r) => r.kind === 'PROJECT')?.title}</Fact><Fact label={C('form.category')}>{C(`category.${c.project.category}`)}</Fact><Fact label={C('inbox.stage')}>{C(`stage.${c.project.stage}`)}</Fact><Fact label={C('part.method')}>{c.assessment.method_id || C('none')} <Chip group="verdict" value={c.assessment.verdict} /></Fact><Fact label={C('record.fingerprint')} wide><span className="break-all font-mono text-caption">{f.content_sha256}</span></Fact></FactList>
            <div className="flex flex-wrap gap-2">{['json', 'csv'].map((x) => <Button key={x} size="sm" disabled={action.busy} onClick={() => action.run(async () => { await esgSaveDownload(`${CARBON}/reviews/${id}/export?format=${x}`, `project-file.${x}`); return true; })}>{C(`outside.${x}`)}</Button>)}</div><Notice error={action.error} />
          </Panel>
          <Panel title={C('inbox.gaps')}>{c.gaps.length ? <ul className="list-disc space-y-1 pl-5 text-ui text-fg-primary" data-gaps>{c.gaps.map((g) => <li key={g}>{gap(g)}</li>)}</ul> : <Quiet>{C('inbox.noGaps')}</Quiet>}{c.findings.length > 0 && <Findings items={c.findings} names={null} onOpen={() => {}} />}</Panel>
          <Panel title={C('evidence.title')}>{c.evidence.length === 0 ? <Quiet>{C('evidence.empty')}</Quiet> : <Table caption={C('asTable', { title: C('evidence.title') })} rows={c.evidence} columns={[{ key: 'title', label: C('evidence.name'), render: (e) => <span className="block max-w-[18rem] break-words">{code('source', e.title)}</span> }, { key: 'source', label: C('evidence.source'), render: (e) => C(`source.${e.source}`) }, { key: 'time', label: C('evidence.time'), render: (e) => (e.first ? day(e.first, e.last || e.first) : C('evidence.timeless')) }, { key: 'counts', label: C('evidence.counts'), render: (e) => <Fit evidence={e} /> }]} />}</Panel>
          <Panel title={C('risk.title')}><dl className="space-y-3">{Object.entries(c.risk.rows).map(([k, r]) => <div key={k}><dt className="flex flex-wrap items-center gap-x-4 text-ui font-medium text-fg-primary">{C(`risk.kind.${k}`)}<Chip group="risk.state" value={r.state} /></dt>{r.text && <dd className="max-w-prose break-words text-ui text-fg-secondary">{r.text} {r.plan}</dd>}</div>)}</dl></Panel>
          {f.opinions.length > 0 && <Panel title={C('inbox.opinion')}>{f.opinions.map((o) => <Opinion key={o.id} opinion={o} />)}</Panel>}
          <Panel title={C('inbox.send')} description={C('outside.peopleNote')}>
            <Said>{said}</Said>
            <div className="max-w-prose"><Form key={f.opinions.length} name="opinion" submit={C('inbox.send')} send={send} onDone={() => { setSaid(C('inbox.sent')); state.reload(); }}>
              <Select name="conclusion" label={C('inbox.conclusion')} options={['FINDINGS_OPEN', 'COMMENTS_ONLY', 'NO_FURTHER_COMMENTS'].map((x) => [x, C(`conclusion.${x}`)])} />
              <Area name="comment" label={C('inbox.comment')} required minLength={3} rows={4} /><Area name="findings" label={C('inbox.findings')} rows={4} />
              <fieldset className="space-y-1"><legend className="text-caption font-medium text-fg-secondary">{C('inbox.interest')}</legend>{['no', 'yes'].map((x) => <label key={x} className="flex items-center gap-3 py-1.5 text-ui text-fg-primary"><input type="radio" name="conflict" value={x} required className="h-5 w-5 accent-accent" />{C(x === 'yes' ? 'review.hasInterest' : 'review.noInterest')}</label>)}</fieldset>
              <Area name="interest" label={C('inbox.interestText')} required minLength={3} />
            </Form></div>
          </Panel>
        </div>)}</Loading>
    </div>);
}
