'use client';

// The disclosure matrix, the evidence behind it, and one requirement with its source, its entries and its review.
import { useState } from 'react';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { FilterBar } from '../../../../components/ui/FilterBar';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, Table, personName, useAction, useEsgData } from '../ui';
import { API, useComplianceTexts } from './texts';
import { CLASSES, Check, ClassChip, NeedList, ReviewForm, Reviews, TextArea } from './parts';
import { TIMING_TONE } from './ReadinessViews';

const REASONS = ['NOT_APPLICABLE', 'LEGAL_PROHIBITION', 'CONFIDENTIALITY', 'INFORMATION_UNAVAILABLE'];

export function SourceFacts({ source: s }) {
  const { C, code } = useComplianceTexts();
  return (
    <FactList>
      <Fact label={C('source.title')} wide>{s.url ? <a href={s.url} target="_blank" rel="noreferrer" className="text-accent underline underline-offset-2">{s.title}</a> : s.title}</Fact>
      <Fact label={C('source.publisher')}>{s.publisher}</Fact><Fact label={C('source.identifier')}>{s.identifier}</Fact>
      <Fact label={C('source.published')}>{s.published || C('source.notInText')}</Fact><Fact label={C('source.effective')}>{s.effective ? `${s.effective}${s.ended ? ` – ${s.ended}` : ''}` : C('source.notInText')}</Fact>
      <Fact label={C('source.read')}>{code('read', s.read)}</Fact><Fact label={C('source.access')}>{code('access', s.access)}</Fact>
      <Fact label={C('source.retrieved')}>{s.retrieved}</Fact><Fact label={C('source.superseded')}>{s.superseded_by}</Fact>
      {s.sha256 && <Fact label="SHA-256" wide><span className="break-all font-mono text-caption">{s.sha256}</span></Fact>}
      <Fact label={C('source.note')} wide>{s.note}</Fact>
    </FactList>);
}

function EntryForm({ r, period, fields, onSaved }) {
  const { C, t, word } = useComplianceTexts();
  const action = useAction();
  const documents = useEsgData('/api/esg/evidence-documents?limit=100');
  const old = r.answer?.content;
  const [applies, setApplies] = useState(old?.applicability || 'APPLICABLE');
  const wanted = r.needs.filter((n) => n.need.startsWith('entry:')).map((n) => n.need.slice(6));
  const save = async (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const body = { period_id: period, applicability: applies, omission: applies === 'NOT_APPLICABLE' ? f.get('omission') : null, justification: f.get('justification') || null, responsible: f.get('responsible') || null, documents: f.getAll('document'),
      fields: Object.fromEntries(wanted.map((k) => [k, f.get(`field-${k}`)]).filter(([, v]) => v)), base_version: r.answer?.version || null };
    if (await action.run(() => esgSend('PUT', `${API}/answers/${r.id}`, body), C('entry.saved'))) onSaved();
  };
  return (
    <form onSubmit={save} className="space-y-4" data-entry-form>
      <Select label={C('entry.applies')} value={applies} onChange={(e) => setApplies(e.target.value)} options={['APPLICABLE', 'NOT_APPLICABLE'].map((x) => [x, C(`applicability.${x}`)])} />
      {applies === 'NOT_APPLICABLE' ? <>
        <Select label={C('entry.omission')} name="omission" defaultValue={old?.omission || 'NOT_APPLICABLE'} options={REASONS.map((x) => [x, C(`omission.${x}`)])} />
        <TextArea label={C('entry.justification')} name="justification" required defaultValue={old?.justification || ''} /></>
        : wanted.map((k) => <TextArea key={k} label={word(fields[k])} name={`field-${k}`} defaultValue={old?.fields?.[k] || ''} />)}
      <Input label={C('responsible')} name="responsible" maxLength={200} defaultValue={old?.responsible || ''} />
      {documents.data?.items?.length > 0 && (
        <fieldset><legend className="text-caption font-medium text-fg-secondary">{C('entry.documents')}</legend>
          <div className="mt-1 max-h-56 overflow-y-auto rounded-control border border-border-subtle px-3">{documents.data.items.map((d) => <Check key={d.id} name="document" value={d.id} defaultChecked={old?.documents?.includes(d.id)} label={<span className="min-w-0 break-words">{d.filename} <span className="text-caption text-fg-secondary">({t(`workspace.status.${d.status}`, d.status)})</span></span>} />)}</div>
        </fieldset>)}
      <Notice error={action.error} message={action.message} />
      <Button type="submit" variant="primary" loading={action.busy}>{C('entry.save')}</Button>
    </form>);
}

function RequirementDrawer({ r, data, fields, facts, me, can, onClose, onChanged }) {
  const { C, t, own, word, code } = useComplianceTexts();
  const source = data.sources.find((s) => s.id === r.source);
  const editable = can.write && data.period && r.applicability !== 'NOT_EVALUATED' && r.verified;
  return (
    <EvidenceDrawer title={`${r.ref}: ${own(r, 'title')}`} subtitle={own(data.framework, 'name')} onClose={onClose} data-requirement-drawer={r.id}>
      <div className="space-y-6">
        <EvidenceSection title={C('state.title')}>
          <ClassChip value={r.class} />
          <p className="text-ui text-fg-secondary">{C(`classNote.${r.class}`)}</p>
          {r.justification && <p className="text-ui text-fg-primary">{code('why', r.justification.code, { text: r.justification.text || '', fact: word(facts[r.justification.fact]), start: r.justification.start || '', end: r.justification.end || '' })}</p>}
          <FactList>
            <Fact label={C('applicability.title')}>{C(`applicability.${r.applicability}`)}</Fact><Fact label={C('worklist.next')}>{C(`action.${r.action}`)}</Fact>
            <Fact label={C('duty.title')}>{C(`duty.${r.duty}`)}</Fact><Fact label={C('whom.binds')}>{C(`addressee.${r.addressee}`)}</Fact>
            <Fact label={C('responsible')}>{r.responsible}</Fact><Fact label={C('valid')}>{r.valid_to}</Fact>
          </FactList>
        </EvidenceSection>
        {r.needs.length > 0 && <EvidenceSection title={C('evidence.behind')}><NeedList needs={r.needs} fields={fields} /></EvidenceSection>}
        <EvidenceSection title={C('source.section')}>
          <p className="text-ui text-fg-primary">{r.verified ? `${r.provision}${r.page ? `, ${C('source.page', { page: r.page })}` : ''}` : C('source.unverified')}</p>
          {source && <SourceFacts source={source} />}
        </EvidenceSection>
        {editable && <EvidenceSection title={C('entry.title')}><EntryForm key={r.answer?.id || 'new'} r={r} period={data.period.id} fields={fields} onSaved={onChanged} /></EvidenceSection>}
        {r.answer && <EvidenceSection title={C('review.title')}>
          <p className="text-ui text-fg-secondary">{C('entry.by', { n: r.answer.version, who: personName(r.answer.created_by, t) })}</p>
          {!editable && Object.entries(r.answer.content.fields).map(([k, v]) => <p key={k} className="whitespace-pre-wrap text-ui text-fg-primary">{v}</p>)}
          <Reviews items={r.answer.reviews} />
          {can.review && r.answer.created_by !== me && !r.answer.reviews.length && <ReviewForm record={r.answer} onDone={onChanged} />}
        </EvidenceSection>}
      </div>
    </EvidenceDrawer>);
}

function FrameworkBar({ d, frameworks, framework, choose, children }) {
  const { C, own, code } = useComplianceTexts();
  return (
    <>
      <FilterBar label={C('worklist.filters')}>
        <Select label={C('framework')} value={framework} onChange={(e) => choose(e.target.value)} options={frameworks.map((f) => [f.id, own(f, 'name')])} />
        {children}
      </FilterBar>
      {d && <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-ui text-fg-secondary" data-timing={d.timing.state}><StatusChip tone={TIMING_TONE[d.timing.state]}>{C(`timing.${d.timing.state}`)}</StatusChip><span>{code('timingNote', d.timing.by, { date: d.timing.date || '—', start: d.timing.start || '—', end: d.timing.end || C('source.today') })}</span></p>}
    </>);
}

export function RequirementsView({ overview, state, framework, setFramework, opened, setOpened, me, can }) {
  const { C, own, need } = useComplianceTexts();
  const [only, setOnly] = useState('');
  const d = state.data;
  const fields = overview.data?.fields || {};
  const rows = (d?.requirements || []).filter((r) => !only || r.class === only);
  const current = d?.requirements.find((r) => r.id === opened);
  const changed = () => { state.reload(); overview.reload(); };
  return (
    <Panel title={C('matrix.title')} description={C('matrix.note')}>
      <FrameworkBar d={d} frameworks={overview.data?.frameworks || []} framework={framework} choose={setFramework}>
        <Select label={C('state.title')} value={only} onChange={(e) => setOnly(e.target.value)} options={[['', C('all')], ...CLASSES.map((c) => [c, C(`class.${c}`)])]} />
      </FrameworkBar>
      <Loading state={state} tall>
        {rows.length === 0 && <p className="text-ui text-fg-secondary">{C('worklist.none')}</p>}
        {rows.length > 0 && <Table caption={C('asTable', { what: C('matrix.title') })} tall rows={rows} rowProps={(r) => ({ 'data-requirement': r.id, 'data-row-class': r.class })} columns={[
          { key: 'ref', label: C('requirement'), render: (r) => <div className="max-w-xs"><span className="text-caption text-fg-secondary">{r.ref}</span><span className="block font-medium">{own(r, 'title')}</span></div> },
          { key: 'applicability', label: C('applicability.title'), render: (r) => <div className="max-w-[11rem]">{C(`applicability.${r.applicability}`)}</div> },
          { key: 'class', label: C('state.title'), render: (r) => <ClassChip value={r.class} /> },
          { key: 'missing', label: C('missing'), render: (r) => <div className="max-w-xs text-fg-secondary">{r.missing.map((n) => need(n, fields)).join('; ') || '—'}</div> },
          { key: 'review', label: C('review.title'), render: (r) => C(`reviewState.${r.review}`) },
          { key: 'valid_to', label: C('valid') }, { key: 'responsible', label: C('responsible') },
          { key: 'open', label: C('versions.actions'), hideLabel: true, align: 'right', render: (r) => <Button size="sm" onClick={() => setOpened(r.id)}>{C('open')}<span className="sr-only">: {r.ref}</span></Button> }]} />}
      </Loading>
      {current && <RequirementDrawer r={current} data={d} fields={fields} facts={overview.data?.facts || {}} me={me} can={can} onClose={() => setOpened('')} onChanged={changed} />}
    </Panel>);
}

/** The same requirements seen from the evidence: one row for each piece of information, with everything that waits for it. */
export function EvidenceView({ overview, state, framework, setFramework }) {
  const { C, need, code } = useComplianceTexts();
  const d = state.data;
  const rows = Object.values((d?.requirements || []).filter((r) => r.applicability !== 'NOT_APPLICABLE').reduce((all, r) => {
    for (const n of r.needs) {
      const own = n.need.startsWith('entry:'); // a written entry belongs to its requirement; the same words elsewhere are another entry
      const key = own ? `${n.need}/${r.id}` : n.need;
      (all[key] ||= { ...n, id: key, refs: [] }).refs.push(r.ref);
    }
    return all;
  }, {}));
  const order = ['MISSING', 'BLOCKED', 'EXPIRED', 'UNDATED', 'PARTIAL', 'UNREVIEWED', 'MET'];
  rows.sort((a, b) => order.indexOf(a.state) - order.indexOf(b.state));
  const tone = { MET: 'info', MISSING: 'danger', BLOCKED: 'danger', EXPIRED: 'danger' };
  return (
    <Panel title={C('evidence.title')} description={C('evidence.note')}>
      <FrameworkBar d={d} frameworks={overview.data?.frameworks || []} framework={framework} choose={setFramework} />
      <Loading state={state} tall>
        {rows.length === 0 ? <p className="text-ui text-fg-secondary">{C('evidence.none')}</p> : <Table caption={C('asTable', { what: C('evidence.title') })} tall rows={rows} rowProps={(n) => ({ 'data-need': n.need, 'data-need-state': n.state })} columns={[
          { key: 'need', label: C('evidence.information'), render: (n) => <div className="max-w-sm font-medium">{need(n.need, overview.data?.fields)}</div> },
          { key: 'kind', label: C('evidence.from'), render: (n) => C(`from.${n.need.split(':')[0]}`) },
          { key: 'state', label: C('state.title'), render: (n) => <><StatusChip tone={tone[n.state] || 'waiting'}>{C(`need.${n.state}`)}</StatusChip>{n.detail && <span className="block max-w-xs text-caption text-fg-secondary">{code('detail', n.detail, { count: n.months })}</span>}</> },
          { key: 'valid_to', label: C('valid') },
          { key: 'refs', label: C('evidence.usedBy'), render: (n) => <div className="max-w-sm text-fg-secondary">{n.refs.join(', ')}</div> }]} />}
      </Loading>
    </Panel>);
}
