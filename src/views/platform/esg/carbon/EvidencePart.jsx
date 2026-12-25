'use client';

// Evidence is chosen from the other sections and never typed. Whether it may count is said by the service.
import { useMemo, useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Panel, Select, Table, formatQuantity, useEsgData } from '../ui';
import { Area, EvidenceDrawer, Fact, FactList, Fit, Folded, Form, Quiet, RecordLine, Said, grid } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const SOURCES = ['ACTIVITY', 'BILL', 'DOCUMENT', 'METER', 'CALIBRATION', 'INVENTORY', 'GEO', 'FIELD', 'COMPLIANCE', 'FORECAST', 'PLAN'];
const WHOLE = ['INVENTORY', 'GEO', 'FIELD', 'COMPLIANCE', 'FORECAST', 'PLAN'];
const PURPOSES = ['MONITORING', 'BASELINE', 'ADDITIONALITY', 'RISK', 'OWNERSHIP', 'CONDITION', 'OTHER'];

export default function EvidencePart({ project: p, reload, can, me }) {
  const { C, day, figure } = useCarbonTexts();
  const [open, setOpen] = useState(null);
  const [said, setSaid] = useState(null);
  const over = ['WITHDRAWN', 'CLOSED'].includes(p.stage);
  const shown = p.evidence.find((e) => e.record_key === open);
  const name = (e) => (e.content.hidden ? C(`source.${e.content.source}`) : e.title);
  const time = (c) => (c.first ? day(c.first, c.last || c.first) : C('evidence.timeless'));
  return (
    <Panel title={C('evidence.title')} description={C('evidence.note')}>
      <Said>{said}</Said>
      {can.write && !over && <Folded label={C('evidence.add')} name="evidence">{(close) => <LinkForm project={p} can={can} onCancel={close} onDone={() => { close(); setSaid(C('form.saved')); reload(); }} />}</Folded>}
      {p.evidence.length === 0 ? <Quiet>{C('evidence.empty')}</Quiet> : (
        <Table caption={C('asTable', { title: C('evidence.title') })} rows={p.evidence} rowKey="record_key" rowProps={(e) => ({ 'data-evidence': e.content.source })} columns={[
          { key: 'title', label: C('evidence.name'), render: (e) => <span className="block max-w-[18rem] break-words">{name(e)}<span className="block text-caption text-fg-muted">{C(`source.${e.content.source}`)}, {C(`nature.${e.content.nature}`)}</span></span> },
          { key: 'purpose', label: C('evidence.purpose'), render: (e) => C(`purpose.${e.content.purpose}`) },
          { key: 'time', label: C('evidence.time'), render: (e) => time(e.content) },
          { key: 'counts', label: C('evidence.counts'), render: (e) => <Fit evidence={e} /> },
          { key: 'state', label: C('record.decisions'), render: (e) => C(`state.${e.state}`) },
          { key: 'open', label: C('open'), hideLabel: true, render: (e) => <Button size="sm" onClick={() => setOpen(e.record_key)}>{C('open')}<span className="sr-only">: {name(e)}</span></Button> },
        ]} />)}
      {shown && (
        <EvidenceDrawer title={C('evidence.details', { name: name(shown) })} onClose={() => setOpen(null)}>
          <div className="space-y-5" data-evidence-drawer>
            <FactList>
              <Fact label={C('evidence.source')}>{C(`source.${shown.content.source}`)}</Fact><Fact label={C('evidence.counts')}><Fit evidence={shown} /></Fact>
              <Fact label={C('evidence.purpose')}>{C(`purpose.${shown.content.purpose}`)}</Fact><Fact label={C('evidence.time')}>{time(shown.content)}</Fact>
              {shown.content.specialist && <Fact label={C('evidence.specialist')}>{shown.content.specialist}</Fact>}
              {shown.content.note && <Fact label={C('form.note')} wide>{shown.content.note}</Fact>}
              {shown.content.figures.length > 0 && <Fact label={C('evidence.figures')} wide><ul>{shown.content.figures.map((f, i) => <li key={i}>{figure(f.key)}: {formatQuantity(f.value)} {f.unit}</li>)}</ul></Fact>}
              <Fact label={C('evidence.versionsOf')} wide><span className="break-all font-mono text-caption">{Object.entries(shown.content.versions || {}).filter(([, v]) => v != null).map(([k, v]) => `${k}: ${v}`).join(', ') || '—'}</span></Fact>
              <Fact label={C('record.fingerprint')} wide><span className="break-all font-mono text-caption">{shown.content.sha256}</span></Fact>
            </FactList>
            <RecordLine record={shown} title={name(shown)} {...{ can, me, reload }} />
          </div>
        </EvidenceDrawer>)}
    </Panel>);
}

function LinkForm({ project: p, can, onDone, onCancel }) {
  const { C } = useCarbonTexts();
  const key = useMemo(() => crypto.randomUUID(), []);
  const [source, setSource] = useState('ACTIVITY');
  const choices = useEsgData(`${CARBON}/evidence-choices?${new URLSearchParams({ source, ...(p.facility_id && !WHOLE.includes(source) ? { facility_id: p.facility_id } : {}) })}`);
  const items = choices.data?.items || [];
  return (
    <Form name="evidence" submit={C('evidence.add')} onCancel={onCancel} onDone={onDone} send={(v) => esgSend('POST', `${CARBON}/projects/${p.id}/evidence`, { source, source_id: v.source_id, first: v.first || null, last: v.last || null, purpose: v.purpose, note: v.note || null, specialist: v.specialist || null, client_key: key })}>
      <div className={grid}>
        <Select label={C('evidence.source')} value={source} onChange={(e) => setSource(e.target.value)} options={SOURCES.filter((s) => !can.facilityOnly || !WHOLE.includes(s)).map((s) => [s, C(`source.${s}`)])} />
        <Select name="source_id" key={`${source}-${items.length}`} required label={C('evidence.record')} disabled={!items.length} hint={choices.data && !items.length ? C('evidence.nothing') : undefined} options={[['', C('evidence.choose')], ...items.map((x) => [x.id, x.label])]} />
        <Select name="purpose" label={C('evidence.purpose')} options={PURPOSES.map((x) => [x, C(`purpose.${x}`)])} />
        {source === 'METER' && <><Input type="date" name="first" required label={C('evidence.first')} hint={C('evidence.daysNote')} /><Input type="date" name="last" required label={C('evidence.last')} /></>}
        {source === 'DOCUMENT' && <Input name="specialist" maxLength={200} label={`${C('evidence.specialist')} (${C('optional')})`} hint={C('evidence.specialistNote')} />}
      </div>
      <Area name="note" label={`${C('form.note')} (${C('optional')})`} />
      {choices.error && <Loading state={choices} />}
    </Form>);
}
