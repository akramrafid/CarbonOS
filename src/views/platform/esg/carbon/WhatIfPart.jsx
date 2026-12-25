'use client';

// A calculation with somebody's own assumptions. The service calculates; the page never calls the result income or a forecast.
import { useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Input, Panel, Select, Table, formatQuantity, useEsgData } from '../ui';
import { bars } from './carbonModel';
import { Form, Folded, Quiet, RecordLine, Tag, grid } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const FIELDS = ['quantity_t', 'delivered_pct', 'cost_each', 'cost_yearly', 'fee_pct', 'first_cost', 'discount_pct', 'spread_pct'];
const NUMBER = '[0-9]{1,12}([.][0-9]{1,6})?';

export default function WhatIfPart({ project: p, reload, can, me }) {
  const { C } = useCarbonTexts();
  const prices = useEsgData(`${CARBON}/prices`).data?.observations.filter((o) => o.state === 'ACCEPTED') || [];
  const [priceId, setPriceId] = useState('');
  const [answer, setAnswer] = useState(null);
  const send = (v) => {
    const { years, ...rest } = v;
    return esgSend('POST', `${CARBON}/scenarios`, { ...rest, years: Number(years), price: v.price || '0', price_id: priceId || null, currency: v.currency || prices.find((o) => o.id === priceId).content.currency });
  };
  const asked = answer && Object.fromEntries([...FIELDS, 'price', 'price_id', 'currency', 'years'].map((k) => [k, answer.assumptions[k]]));
  return (
    <Panel title={C('whatif.title')} description={C('whatif.note')}>
      <Quiet>{C('whatif.needsAmount')}</Quiet>
      <Form name="whatif" submit={C('whatif.calculate')} send={send} onDone={setAnswer}>
        <div className={grid}>
          <Select label={C('whatif.price')} value={priceId} onChange={(e) => setPriceId(e.target.value)} options={[['', C('whatif.ownPrice')], ...prices.map((o) => [o.id, `${o.content.price_t} ${o.content.currency}, ${o.title}`])]} />
          {!priceId && <Input name="price" required pattern={NUMBER} inputMode="decimal" label={C('whatif.input.price')} />}
          {!priceId && <Input name="currency" required pattern="[A-Z]{3}" maxLength={3} defaultValue="USD" label={C('whatif.input.currency')} />}
          {FIELDS.map((k) => <Input key={k} name={k} required pattern={NUMBER} inputMode="decimal" defaultValue={k === 'spread_pct' ? '20' : undefined} label={C(`whatif.input.${k}`)} />)}
          <Input type="number" name="years" required min="1" max="100" step="1" label={C('whatif.input.years')} />
        </div>
      </Form>
      {answer && (
        <div className="space-y-6">
          <Result r={answer} />
          {can.write && <Folded label={C('whatif.keep')} name="keep">{(close) => <Form name="keep" submit={C('whatif.keep')} onDone={() => { close(); reload(); }} send={(v) => esgSend('POST', `${CARBON}/projects/${p.id}/scenarios`, { name: v.name, assumptions: asked })}><Input name="name" required maxLength={200} label={C('whatif.name')} /></Form>}</Folded>}
        </div>)}
      <section className="space-y-4 border-t border-border-subtle pt-6" aria-label={C('whatif.saved')}>
        <h3 className="text-base font-semibold text-fg-primary">{C('whatif.saved')}</h3>
        {p.scenarios.length === 0 && <Quiet>{C('whatif.none')}</Quiet>}
        {p.scenarios.map((s) => <details key={s.id} className="text-ui" data-scenario><summary className="cursor-pointer py-2 font-medium text-fg-primary">{s.title}: {formatQuantity(s.content.result, 2)} {s.content.currency}</summary><div className="space-y-4 pt-2"><Result r={s.content} /><RecordLine record={s} {...{ can, me, reload }} /></div></details>)}
      </section>
    </Panel>);
}

function Result({ r }) {
  const { C } = useCarbonTexts();
  const money = (v) => `${formatQuantity(v, 2)} ${r.currency}`;
  const chart = bars(r.sensitivity, r.result);
  return (
    <section className="space-y-4" aria-label={C('whatif.result')} data-result={r.result}>
      <Tag data-scenario-label>{C('whatif.label')}</Tag>
      <dl className="grid gap-4 sm:grid-cols-3">
        {[['result', money(r.result)], ['perYear', money(r.yearly[0].value)], ['breakEven', r.break_even_price === null ? C('whatif.noBreakEven') : money(r.break_even_price)]].map(([k, v]) => <div key={k}><dt className="text-caption text-fg-muted">{C(`whatif.${k}`)}</dt><dd className="mt-1 break-words text-h3 font-bold tabular-nums text-fg-primary">{v}</dd></div>)}
      </dl>
      <div className="space-y-2">
        <h3 className="text-ui font-semibold text-fg-primary">{C('whatif.sensitivity')}</h3><Quiet>{C('whatif.sensitivityNote', { pct: r.assumptions.spread_pct })}</Quiet>
        <Table caption={C('whatif.sensitivity')} rows={chart.rows} rowKey="input" columns={[
          { key: 'input', label: C('whatif.sensitivity'), render: (b) => C(`whatif.input.${b.input}`) },
          { key: 'bar', label: '', hideLabel: true, render: (b) => <span aria-hidden="true" className="relative block h-4 w-40 bg-bg-muted sm:w-56"><span className="absolute inset-y-0 min-w-[2px] bg-status-info" style={{ left: `${b.left}%`, width: `${b.width}%` }} /><span className="absolute inset-y-0 border-l border-fg-primary" style={{ left: `${chart.middle}%` }} /></span> },
          { key: 'low', label: C('whatif.from'), align: 'right', render: (b) => money(b.low) }, { key: 'high', label: C('whatif.to'), align: 'right', render: (b) => money(b.high) },
        ]} />
      </div>
    </section>);
}
