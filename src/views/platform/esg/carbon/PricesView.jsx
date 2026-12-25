'use client';

// Prices that somebody read in a named source. Without an accepted observation the page says that no price is available.
import { useMemo, useState } from 'react';
import { EmptyState } from '../../../../components/ui/States';
import { esgSend } from '../../../../lib/esgApi';
import { Input, Loading, Panel, Select, Table, formatQuantity, useEsgData } from '../ui';
import { CATEGORIES } from './carbonModel';
import { Area, Folded, Form, Quiet, RecordLine, Said, Tag, grid } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const BASIS = ['TRADE', 'OFFER', 'INDEX', 'AUCTION', 'PUBLISHED_AVERAGE'];
const UNITS = ['tCO2e', 'kgCO2e', 'ktCO2e', 'MtCO2e', 'short_tCO2e'];
const NUMBER = '[0-9]{1,12}([.][0-9]{1,6})?';

export default function PricesView({ can, me, isDemo }) {
  const { C, day } = useCarbonTexts();
  const state = useEsgData(`${CARBON}/prices`);
  const [said, setSaid] = useState(null);
  const d = state.data;
  return (
    <Panel title={C('prices.title')} description={C('prices.note')}>
      <Said>{said}</Said>
      <Loading state={state}>{d && (
        <div className="space-y-8" data-prices={d.state}>
          {d.state === 'UNAVAILABLE' ? <EmptyState title={C('prices.unavailable')}>{C('prices.unavailableNote')}</EmptyState> : (
            <section className="space-y-3" aria-label={C('prices.groups')}>
              <h3 className="text-base font-semibold text-fg-primary">{C('prices.groups')}</h3><Quiet>{C('prices.groupsNote')}</Quiet>
              {isDemo && <p className="flex flex-wrap items-center gap-3 text-ui text-fg-secondary"><Tag data-example>{C('example')}</Tag>{C('prices.example')}</p>}
              <Table caption={C('asTable', { title: C('prices.groups') })} rows={d.groups.map((g, i) => ({ ...g, i }))} rowKey="i" columns={[
                { key: 'what', label: C('prices.programme'), render: (g) => <span>{g.programme}<span className="block text-caption text-fg-muted">{C(`category.${g.category}`)}, {g.vintage}, {C(`prices.basisKind.${g.basis}`)}</span></span> },
                ...['low', 'middle', 'high'].map((k) => ({ key: k, label: C(`prices.${k}`), align: 'right', render: (g) => `${formatQuantity(g[k], 2)} ${g.currency}` })),
                { key: 'count', label: C('prices.count'), align: 'right' }, { key: 'time', label: C('evidence.time'), render: (g) => day(g.first, g.last) },
              ]} />
            </section>)}
          <section className="space-y-3" aria-label={C('prices.observations')}>
            <h3 className="text-base font-semibold text-fg-primary">{C('prices.observations')}</h3>
            {d.observations.length === 0 && <Quiet>{C('prices.none')}</Quiet>}
            <ul className="space-y-6">{d.observations.map((o) => (
              <li key={o.id} className="space-y-2" data-price>
                <p className="text-ui font-semibold text-fg-primary">{formatQuantity(o.content.price, 2)} {o.content.currency} / {o.content.unit} <span className="font-normal text-fg-secondary">{o.content.programme}, {C(`category.${o.content.category}`)}, {o.content.vintage}, {C(`prices.basisKind.${o.content.basis}`)}</span></p>
                <p className="break-words text-ui text-fg-secondary">{o.content.source}, {day(o.content.observed_on)}. {o.content.permission}</p>
                <p className="break-all font-mono text-caption text-fg-secondary">{o.content.url}</p>
                <p className="text-ui text-fg-primary">{C('prices.perTonne')}: {formatQuantity(o.content.price_t, 2)} {o.content.currency}{o.content.converted_t && ` = ${formatQuantity(o.content.converted_t, 2)} ${o.content.fx.currency} (${o.content.fx.rate}, ${o.content.fx.source}, ${day(o.content.fx.day)})`}</p>
                <RecordLine record={o} {...{ can, me }} reload={state.reload} />
              </li>))}</ul>
          </section>
          {can.write && <Folded label={C('prices.add')} name="price">{(close) => <PriceForm onCancel={close} onDone={() => { close(); setSaid(C('form.saved')); state.reload(); }} />}</Folded>}
        </div>)}</Loading>
    </Panel>);
}

function PriceForm({ onDone, onCancel }) {
  const { C } = useCarbonTexts();
  const key = useMemo(() => crypto.randomUUID(), []);
  const [convert, setConvert] = useState(false);
  const send = ({ fx_currency, fx_rate, fx_source, fx_day, ...v }) => esgSend('POST', `${CARBON}/prices`, { ...v, vintage: Number(v.vintage), fx: convert ? { currency: fx_currency, rate: fx_rate, source: fx_source, day: fx_day } : null, client_key: key });
  const money = { required: true, pattern: '[A-Z]{3}', maxLength: 3 };
  return (
    <Form name="price" submit={C('prices.add')} send={send} onDone={onDone} onCancel={onCancel}>
      <div className={grid}>
        <Input name="source" required maxLength={200} label={C('prices.source')} /><Input name="url" type="url" required maxLength={500} pattern="https://.+" label={C('prices.url')} /><Input type="date" name="observed_on" required label={C('prices.day')} />
        <Input name="programme" required maxLength={80} label={C('prices.programme')} /><Select name="category" label={C('prices.category')} options={CATEGORIES.map((x) => [x, C(`category.${x}`)])} /><Input type="number" name="vintage" required min="1990" max="2100" step="1" label={C('prices.vintage')} />
        <Select name="basis" label={C('prices.basis')} options={BASIS.map((x) => [x, C(`prices.basisKind.${x}`)])} /><Input name="price" required pattern={NUMBER} inputMode="decimal" label={C('prices.price')} /><Input name="currency" {...money} defaultValue="USD" label={C('prices.currency')} />
        <Select name="unit" label={C('prices.unit')} options={UNITS.map((x) => [x, x])} />
      </div>
      <Area name="permission" label={C('prices.permission')} hint={C('prices.permissionNote')} required minLength={3} />
      <label className="flex items-center gap-3 text-ui text-fg-primary"><input type="checkbox" checked={convert} onChange={(e) => setConvert(e.target.checked)} className="h-5 w-5 accent-accent" />{C('prices.convertTo')}</label>
      {convert && <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"><Input name="fx_currency" {...money} label={C('prices.fxCurrency')} /><Input name="fx_rate" required pattern={NUMBER} inputMode="decimal" label={C('prices.rate')} /><Input name="fx_source" required maxLength={200} label={C('prices.rateSource')} /><Input type="date" name="fx_day" required label={C('prices.rateDay')} /></div>}
    </Form>);
}
