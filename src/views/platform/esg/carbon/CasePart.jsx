'use client';

// The baseline and the question whether the project would happen anyway. Both collect statements and evidence; neither gets a "yes" here.
import { esgSend } from '../../../../lib/esgApi';
import { Input, Loading, Panel, Select, useEsgData } from '../ui';
import { asYesNo, locked, numberOr, yesNo } from './carbonModel';
import { Area, Chip, EvidencePick, Form, Lock, Quiet, RecordLine, ticked } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const PARTS = ['HISTORY', 'WITHOUT_PROJECT', 'RULES', 'ALTERNATIVES', 'BARRIERS', 'CONTROLS'];

export default function CasePart(props) {
  return <><Baseline {...props} /><Additionality {...props} /></>;
}

function Baseline({ project: p, reload, can, me }) {
  const { C } = useCarbonTexts();
  const { record, state, missing } = p.baseline;
  const lock = locked(p, can);
  const send = (v, form) => esgSend('PUT', `${CARBON}/projects/${p.id}/baseline`, { base_version: record?.version ?? null, parts: Object.fromEntries(PARTS.map((k) => [k, { text: v[k] || '', evidence: ticked(form, `e-${k}`) }]).filter(([, x]) => x.text || x.evidence.length)) });
  return (
    <Panel title={C('baseline.title')} description={C('baseline.note')} data-baseline={state}>
      <div className="space-y-2"><Chip group="baseline.state" value={state} />{missing.length > 0 && <Quiet>{C('baseline.missing', { parts: missing.map((k) => C(`baseline.${k}`)).join(', ') })}</Quiet>}</div>
      <Lock why={lock} />
      <Form key={record?.version} name="baseline" submit={C('baseline.save')} disabled={Boolean(lock)} send={send} onDone={reload}>
        <div className="grid gap-x-6 gap-y-5 xl:grid-cols-2">{PARTS.map((k) => { const x = record?.content.parts[k]; return <div key={k} className="space-y-1"><Area name={k} label={C(`baseline.${k}`)} rows={3} defaultValue={x?.text} /><EvidencePick name={`e-${k}`} evidence={p.evidence} chosen={x?.evidence} /></div>; })}</div>
      </Form>
      <RecordLine record={record} title={C('history.kind.BASELINE')} {...{ can, me, reload }} />
    </Panel>);
}

function Additionality({ project: p, reload, can, me }) {
  const { C } = useCarbonTexts();
  const { record, state, steps } = p.additionality;
  const catalogue = useEsgData(p.method ? `${CARBON}/methods` : null);
  const rule = catalogue.data?.items.find((m) => m.id === p.method.content.method_id)?.additionality;
  const lock = locked(p, can);
  const names = steps.flatMap((s) => s.choices);
  const send = (v, form) => esgSend('PUT', `${CARBON}/projects/${p.id}/additionality`, { base_version: record?.version ?? null,
    steps: Object.fromEntries(names.map((k) => [k, { supports: yesNo(v[`s-${k}`]), value: numberOr(v[`v-${k}`]), text: v[`t-${k}`] || null, evidence: ticked(form, `e-${k}`) }]).filter(([, x]) => x.supports !== null || x.value !== null || x.text || x.evidence.length)) });
  const field = (k) => {
    const x = record?.content.steps[k];
    const limit = k === 'COMMON_PRACTICE' && (rule?.common_practice_below != null ? C('additionality.below', { max: rule.common_practice_below }) : rule?.common_practice_max != null ? C('additionality.most', { max: rule.common_practice_max }) : null);
    return (
      <div key={k} className="space-y-3" data-reason={k}>
        <h3 className="text-ui font-semibold text-fg-primary">{C(`additionality.step.${k}`)}</h3>
        <div className="grid gap-4 md:grid-cols-[16rem_minmax(0,1fr)]">
          {limit ? <Input name={`v-${k}`} type="number" min="0" max="100" step="any" label={C('additionality.value')} hint={limit} defaultValue={x?.value ?? ''} />
            : <Select name={`s-${k}`} label={C('additionality.supports')} defaultValue={asYesNo(x?.supports)} options={[['', C('notStated')], ['yes', C('yes')], ['no', C('no')]]} />}
          <Area name={`t-${k}`} label={C('additionality.text')} defaultValue={x?.text || ''} />
        </div>
        <EvidencePick name={`e-${k}`} evidence={p.evidence} chosen={x?.evidence} />
      </div>);
  };
  return (
    <Panel title={C('additionality.title')} description={C('additionality.note')} data-additionality={state}>
      <Chip group="additionality.state" value={state} />
      {!p.method ? <Quiet>{C('additionality.noMethod')}</Quiet> : <Loading state={catalogue}>{rule && (
        <>
          {rule.not_read && <Quiet>{C('additionality.notRead')}</Quiet>}
          <Lock why={lock} />
          <Form key={record?.version} name="additionality" primary={false} submit={C('additionality.save')} disabled={Boolean(lock)} send={send} onDone={reload}>
            <ol className="divide-y divide-border-subtle">{steps.map((s) => (
              <li key={s.choices.join()} className="space-y-4 py-4 first:pt-0">{s.choices.length > 1 && <Quiet>{C('additionality.oneOf', { steps: s.choices.map((k) => C(`additionality.step.${k}`)).join(' / ') })}</Quiet>}{s.choices.map(field)}<Chip group="result" value={s.result} /></li>))}</ol>
          </Form>
        </>)}</Loading>}
      <RecordLine record={record} title={C('history.kind.ADDITIONALITY')} {...{ can, me, reload }} />
    </Panel>);
}
