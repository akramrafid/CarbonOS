'use client';

import { esgSend } from '../../../../lib/esgApi';
import { Input, Panel, Select } from '../ui';
import { locked, numberOr } from './carbonModel';
import { Area, Chip, EvidencePick, Form, Lock, Quiet, RecordLine, ticked } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const KINDS = ['ENVIRONMENT', 'OPERATION', 'GOVERNANCE', 'LAND_RIGHTS', 'DISCONTINUATION', 'LEAKAGE', 'REVERSAL', 'MONITORING_GAP'];

export default function RiskPart({ project: p, reload, can, me }) {
  const { C } = useCarbonTexts();
  const { record, rows, permanence } = p.risk;
  const lock = locked(p, can);
  const rating = record?.content.rating;
  const rated = !['NO_STORAGE', 'NOT_EVALUATED'].includes(permanence.state) && permanence.reasons[0] !== 'METHOD_HAS_OWN_RULE';
  const send = (v, form) => {
    const parts = ['internal', 'external', 'natural'].map((k) => [k, numberOr(v[k])]);
    return esgSend('PUT', `${CARBON}/projects/${p.id}/risk`, { base_version: record?.version ?? null,
      risks: Object.fromEntries(KINDS.map((k) => [k, { text: v[`t-${k}`] || '', plan: v[`p-${k}`] || null, evidence: ticked(form, `e-${k}`) }]).filter(([, x]) => x.text || x.plan || x.evidence.length)),
      rating: parts.every(([, x]) => x !== null) ? { ...Object.fromEntries(parts), tool_version: v.tool_version || '', evidence_key: v.evidence_key || null } : null });
  };
  return (
    <Panel title={C('risk.title')} description={C('risk.note')}>
      <Lock why={lock} />
      <Form key={record?.version} name="risk" submit={C('risk.save')} disabled={Boolean(lock)} send={send} onDone={reload}>
        <ul className="divide-y divide-border-subtle">{KINDS.map((k) => (
          <li key={k} className="space-y-3 py-4 first:pt-0" data-risk={k} data-risk-state={rows[k].state}>
            <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1"><h3 className="text-ui font-semibold text-fg-primary">{C(`risk.kind.${k}`)}</h3><Chip group="risk.state" value={rows[k].state} /></div>
            <div className="grid gap-4 md:grid-cols-2"><Area name={`t-${k}`} label={C('risk.text')} defaultValue={rows[k].text || ''} /><Area name={`p-${k}`} label={C('risk.plan')} defaultValue={rows[k].plan || ''} /></div>
            <EvidencePick name={`e-${k}`} evidence={p.evidence} chosen={record?.content.risks[k]?.evidence} />
          </li>))}</ul>
        <section className="space-y-3 border-t border-border-subtle pt-5" aria-label={C('risk.permanence')} data-permanence={permanence.state}>
          <h3 className="text-base font-semibold text-fg-primary">{C('risk.permanence')}</h3>
          <Chip group="risk.permanenceState" value={permanence.state} />
          {permanence.reasons.map((r) => <Quiet key={r}>{C(`risk.why.${r}`)}</Quiet>)}
          {permanence.buffer_pct !== null && <p className="text-ui text-fg-primary">{C('risk.buffer', { pct: permanence.buffer_pct })}</p>}
          {permanence.source && <p className="text-caption text-fg-muted">{C('risk.source', { source: permanence.source })}</p>}
          {rated && (
            <>
              <h4 className="text-ui font-semibold text-fg-primary">{C('risk.rating')}</h4><Quiet>{C('risk.ratingNote')}</Quiet>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {['internal', 'external', 'natural'].map((k) => <Input key={k} name={k} type="number" min="0" max="100" step="any" label={C(`risk.${k}`)} defaultValue={rating?.[k] ?? ''} />)}
                <Input name="tool_version" label={C('risk.tool')} maxLength={20} defaultValue={rating?.tool_version || ''} />
                <Select name="evidence_key" label={C('risk.file')} defaultValue={rating?.evidence_key || ''} options={[['', C('risk.noFile')], ...p.evidence.map((e) => [e.record_key, e.title])]} />
              </div>
            </>)}
        </section>
      </Form>
      <RecordLine record={record} title={C('risk.title')} {...{ can, me, reload }} />
    </Panel>);
}
