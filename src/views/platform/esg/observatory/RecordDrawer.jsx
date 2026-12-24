'use client';

// One stored record with its content, its fingerprint and every decision about it. The decision of a second person inside the
// organization is never called a verification.
import { useState } from 'react';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { esgSaveDownload, esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Select, personName, useAction, useEsgData } from '../ui';
import { CheckButton } from './ScenePanels';
import { KindChip, StateChip } from './parts';
import { GEO, twoPlaces, useObservatoryTexts } from './texts';

const NEXT = { REVIEW_REQUESTED: ['REVIEWED', 'REJECTED'], REVIEWED: ['ACCEPTED_INTERNALLY', 'REJECTED'], ACCEPTED_INTERNALLY: ['EXTERNALLY_VERIFIED', 'REJECTED'] };

export function RecordDrawer({ id, me, can, onClose, onChanged }) {
  const { G, t, language } = useObservatoryTexts();
  const state = useEsgData(`${GEO}/records/${id}`);
  const r = state.data;
  const again = () => { state.reload(); onChanged(); };
  return (
    <EvidenceDrawer title={r?.title || G('field.details')} subtitle={r && `${personName(r.created_by, t)}, ${formatMoment(r.created_at, language)}`} onClose={onClose} data-record-drawer={r?.kind}>
      <Loading state={state}>{r && (
        <div className="space-y-6">
          <div className="flex flex-wrap gap-x-5 gap-y-1"><StateChip value={r.state} /><KindChip kind={r.kind === 'FIELD' ? 'FIELD' : r.content.analysis === 'CHANGE' ? 'CHANGE' : 'EXPERIMENTAL'} /></div>
          {!r.content_intact && <Notice error={G('check.RECORD_DAMAGED')} />}
          {r.kind === 'FIELD' && !r.content.hidden && <FieldFacts c={r.content} />}
          {r.content.hidden && <Notice error={t('workspace.errors.LOCATION_PROTECTED')} />}
          {r.content.analysis === 'CONTROLS' && <ControlFacts result={r.content.result} />}
          <Fact label={G('scene.fingerprint')}><code className="break-all text-caption">{r.content_sha256}</code></Fact>
          {r.kind !== 'FIELD' && <CheckButton id={r.id} />}
          <EvidenceSection title={G('review.title')}>
            <ul className="space-y-2 text-ui text-fg-secondary">{r.reviews.map((x) => <li key={x.reviewed_at}><span className="font-medium text-fg-primary">{G(`state.${x.decision}`)}</span>, {personName(x.reviewed_by, t)}, {formatMoment(x.reviewed_at, language)}: {x.comment}{x.verifier && ` (${x.verifier})`}</li>)}</ul>
            <Decide record={r} {...{ me, can }} onDone={again} />
          </EvidenceSection>
        </div>)}</Loading>
    </EvidenceDrawer>);
}

function Decide({ record: r, me, can, onDone }) {
  const { G } = useObservatoryTexts();
  const action = useAction();
  const own = r.created_by === me;
  const last = r.reviews.at(-1)?.decision;
  const [decision, setDecision] = useState('');
  const options = r.state === 'SUPERSEDED' ? [] : own ? (can.write && !last ? ['REVIEW_REQUESTED'] : []) : can.review ? (last ? NEXT[last] || [] : ['REVIEWED', 'REJECTED']) : [];
  const allowed = options.filter((d) => d !== 'EXTERNALLY_VERIFIED' || r.kind === 'REPORT');
  if (!allowed.length) return own && can.review ? <p className="text-ui text-fg-secondary">{G('review.own')}</p> : null;
  const chosen = allowed.includes(decision) ? decision : allowed[0];
  const send = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries([...new FormData(e.currentTarget)].filter(([, v]) => v !== ''));
    if (await action.run(() => esgSend('POST', `${GEO}/records/${r.id}/review`, { decision: chosen, ...f }), G('review.done'))) onDone();
  };
  return (
    <form onSubmit={send} className="space-y-3" aria-label={G('review.title')} data-decide>
      <p className="text-caption text-fg-secondary">{G('review.note')}</p>
      <Select label={G('review.decision')} value={chosen} onChange={(e) => setDecision(e.target.value)} options={allowed.map((d) => [d, d === 'REVIEW_REQUESTED' ? G('review.ask') : G(`state.${d}`)])} />
      <Input label={G('review.comment')} name="comment" required minLength={3} maxLength={2000} />
      {chosen === 'EXTERNALLY_VERIFIED' && <><Input label={G('review.verifier')} name="verifier" required maxLength={200} /><Input label={G('review.proof')} name="evidence_id" required maxLength={36} /></>}
      <Notice error={action.error} message={action.message} />
      <Button type="submit" loading={action.busy}>{G('review.send')}</Button>
    </form>);
}

function FieldFacts({ c }) {
  const { G, day, code } = useObservatoryTexts();
  const flat = { ...c, ...c.season, ...c.batch };
  const text = (k, v) => (v === true ? G('f.yes') : v === false ? G('f.no') : k === 'land_cover' ? G(`cover.${v}`) : /^\d{4}-\d\d-\d\d$/.test(v) ? day(v) : typeof v === 'string' ? code('f', v) : v);
  const skip = ['type', 'observed_on', 'surveyor', 'note', 'position', 'documents', 'stage', 'season', 'batch', 'trees', 'design', 'readings', 'result', 'assessment'];
  return (
    <div className="space-y-4" data-field-facts>
      <FactList>
        <Fact label={G('field.date')}>{day(c.observed_on)}</Fact><Fact label={G('field.surveyor')}>{c.surveyor}</Fact>
        {c.position && <Fact label={G('field.position')}>{c.position[1].toFixed(5)}, {c.position[0].toFixed(5)}</Fact>}
        {Object.entries(flat).filter(([k, v]) => !skip.includes(k) && v !== null && typeof v !== 'object').map(([k, v]) => <Fact key={k} label={G(`f.${k}`)}>{text(k, v)}</Fact>)}
        {c.note && <Fact wide label={G('field.remark')}>{c.note}</Fact>}
      </FactList>
      {c.result && <div className="space-y-1"><StateChip value={c.result.status} group="status" />
        {c.result.agb_t_per_ha != null ? <p className="text-ui text-fg-primary"><strong className="tabular-nums">{c.result.agb_t_per_ha.toFixed(1)} t/ha</strong> <span className="text-fg-secondary">{G('practice.plots')}</span></p> : c.result.reasons?.map((x) => <p key={x} className="text-ui text-fg-secondary">{code('reason', x)}</p>)}</div>}
      {c.readings?.length > 0 && <p className="text-ui tabular-nums text-fg-secondary">{c.readings.map((x) => `${day(x.date)}: ${x.level_cm} cm`).join('; ')}</p>}
      {c.documents.length > 0 && <ul className="space-y-1">{c.documents.map((d, i) => <li key={d}><Button size="sm" variant="ghost" onClick={() => esgSaveDownload(`/api/esg/evidence-documents/${d}/file`, 'document')}>{G('field.documents')} {i + 1}</Button></li>)}</ul>}
    </div>);
}

function ControlFacts({ result }) {
  const { G, code } = useObservatoryTexts();
  return (
    <div className="space-y-2" data-controls={result.status}><StateChip value={result.status} group="status" />
      {result.reasons?.map((x) => <p key={x} className="text-ui text-fg-secondary">{code('reason', x)}</p>)}
      {result.match?.sdm && <p className="text-ui text-fg-secondary">{G('controls.balance', { sdm: twoPlaces(Math.max(...result.match.sdm)) })}</p>}
      <p className="text-ui text-fg-secondary">{G('controls.additional')}</p></div>);
}
