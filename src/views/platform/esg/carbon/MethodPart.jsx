'use client';

// The published conditions of one methodology against what was answered. The verdict comes from the service.
import { useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Input, Loading, Panel, Select, useEsgData } from '../ui';
import { asYesNo, locked, numberOr, yesNo } from './carbonModel';
import { Chip, EvidencePick, Form, Lock, Quiet, RecordLine, ticked } from './parts';
import { CARBON, useCarbonTexts } from './texts';

export default function MethodPart({ project: p, reload, can, me }) {
  const { C, own, day } = useCarbonTexts();
  const catalogue = useEsgData(`${CARBON}/methods`);
  const [chosen, setChosen] = useState(p.method?.content.method_id || '');
  const items = catalogue.data?.items || [];
  const m = items.find((x) => x.id === chosen);
  const lock = locked(p, can);
  const saved = chosen === p.method?.content.method_id;
  const answers = saved ? p.method.content.answers : {};
  const a = p.assessment;
  const line = (id) => (saved ? a.conditions.find((x) => x.id === id) : null);
  const mine = items.filter((x) => x.categories.includes(p.category));
  const label = (x) => `${x.name} ${x.version}, ${C(`methodState.${x.state}`)}`;
  const send = (v, form) => esgSend('PUT', `${CARBON}/projects/${p.id}/method`, {
    method_id: chosen, base_version: p.method?.version ?? null,
    answers: Object.fromEntries(m.checks.map((c) => [c.id, { value: typeof c.expect === 'boolean' ? yesNo(v[`v-${c.id}`]) : numberOr(v[`v-${c.id}`]), note: v[`n-${c.id}`] || null, evidence: ticked(form, `e-${c.id}`) }]).filter(([, x]) => x.value !== null || x.note || x.evidence.length)),
  });
  return (
    <Panel title={C('method.title')} description={C('method.note')}>
      <div className="space-y-2" data-verdict={a.verdict}><Chip group="verdict" value={a.verdict} />{a.reasons.map((r) => <Quiet key={r}>{C(`reason.${r}`)}</Quiet>)}</div>
      <Lock why={lock} />
      <Loading state={catalogue}>{catalogue.data && (
        <>
          <Select label={C('method.choose')} value={chosen} disabled={Boolean(lock)} onChange={(e) => setChosen(e.target.value)}
            options={[['', C('method.chooseFirst')], ...mine.map((x) => [x.id, label(x)]), ...items.filter((x) => !mine.includes(x)).map((x) => [x.id, C('method.other', { name: label(x) })])]} />
          {m && (
            <>
              <div className="space-y-1 text-ui text-fg-secondary"><p className="flex flex-wrap items-center gap-x-4 gap-y-1"><Chip group="methodState" value={m.state} /><span>{C(m.text_read ? 'method.readHere' : 'method.notReadHere')}</span><a href={m.url} target="_blank" rel="noreferrer" className="font-medium text-accent underline underline-offset-4">{C('method.source')}</a></p>{m.note && <p className="max-w-prose">{own(m.note)}</p>}</div>
              <Form key={`${chosen}-${p.method?.version}`} name="method" submit={C('method.save')} disabled={Boolean(lock)} send={send} onDone={reload}>
                {m.checks.length === 0 && <Quiet>{C('method.noConditions')}</Quiet>}
                <ul className="divide-y divide-border-subtle" aria-label={C('method.conditions')}>
                  {m.checks.map((c) => {
                    const x = answers[c.id];
                    const number = typeof c.expect !== 'boolean';
                    return (
                      <li key={c.id} data-condition={c.id} data-result={line(c.id)?.result} className="grid gap-4 py-4 first:pt-0 md:grid-cols-[minmax(0,1fr)_16rem]">
                        <div className="min-w-0 space-y-1.5"><p className="max-w-prose text-ui text-fg-primary">{own(c)}</p><p className="text-caption text-fg-muted">{C('method.ref', { ref: c.ref })}</p>{line(c.id) && <Chip group="result" value={line(c.id).result} />}<EvidencePick name={`e-${c.id}`} evidence={p.evidence} chosen={x?.evidence} /></div>
                        <div className="space-y-3">
                          {number ? <Input name={`v-${c.id}`} type="number" step="any" min="0" label={C('method.atMost', { max: c.expect.max, unit: c.expect.unit || '' })} defaultValue={x?.value ?? ''} />
                            : <Select name={`v-${c.id}`} label={C('method.answer')} defaultValue={asYesNo(x?.value)} options={[['', C('notStated')], ['yes', C('yes')], ['no', C('no')]]} />}
                          <Input name={`n-${c.id}`} label={`${C('form.note')} (${C('optional')})`} maxLength={2000} defaultValue={x?.note || ''} />
                        </div>
                      </li>);
                  })}
                </ul>
              </Form>
              {m.demands.length > 0 && <section className="space-y-2" aria-label={C('method.demands')}><h3 className="text-base font-semibold text-fg-primary">{C('method.demands')}</h3><ul className="space-y-2 text-ui text-fg-secondary">{m.demands.map((d) => <li key={d.group}><strong className="font-semibold text-fg-primary">{C(`method.group.${d.group}`)}</strong> ({C('method.ref', { ref: d.ref })}). {own(d)}</li>)}</ul></section>}
            </>)}
          <p className="text-caption text-fg-muted">{C('method.checked', { day: day(catalogue.data.checked_on) })}. {own(catalogue.data.note)}</p>
        </>)}</Loading>
      <RecordLine record={p.method} title={C('part.method')} {...{ can, me, reload }} />
      {a.deadlines.length > 0 && <section className="space-y-2" aria-label={C('method.deadlines')}><h3 className="text-base font-semibold text-fg-primary">{C('method.deadlines')}</h3><Quiet>{C('method.deadlineNote')}</Quiet><ul className="text-ui text-fg-primary">{a.deadlines.map((d) => <li key={d.step}>{C(`method.deadline.${d.step}`)} {C('method.until', { day: day(d.until) })}{d.passed && `, ${C('method.passed')}`}</li>)}</ul></section>}
    </Panel>);
}
