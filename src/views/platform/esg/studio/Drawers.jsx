'use client';

// Reading and changing what the plan is worked out from. Every number has its class of evidence and its source beside it;
// an empty field stays empty, and the service then says that it is missing.
import { useState } from 'react';
import { Dialog } from '../../../../components/ui/Dialog';
import { EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { Button, Input, Select, Table } from '../ui';
import { CLASSES, COMMON, ELECTRIC, PLACE, PRICES, STEAM, readAssumptions } from './studioModel';
import { useStudioTexts } from './texts';

const FORM = 'studio-form';
const Apply = ({ children }) => <Button type="submit" form={FORM} variant="primary">{children}</Button>;

/** rules: { key: { unit, min, max, choices } } */
function AssumptionFields({ keys, rules, values = {}, texts }) {
  const { S, unitOf } = useStudioTexts(texts);
  return keys.map((key) => {
    const rule = rules[key] || { unit: 'money' };
    const given = values[key] || {};
    const unit = unitOf(rule.unit);
    const label = `${S(`input.${key}`)}${unit ? ` (${unit})` : ''}`;
    const options = rule.unit === 'yes/no' ? [['1', S('edit.yes')], ['0', S('edit.no')]] : rule.choices?.map((c) => [c, S(`operation.${c}`)]);
    return (
      <fieldset key={key} data-assumption={key} className="grid grid-cols-2 gap-x-3 gap-y-2 border-t border-border-subtle pt-3">
        <legend className="sr-only">{S(`input.${key}`)}</legend>
        {options ? <Select label={label} name={`${key}.value`} defaultValue={given.value === undefined ? '' : String(given.value)} options={[['', S('edit.choose')], ...options]} />
          : <Input label={label} name={`${key}.value`} type="number" step="any" min={rule.min} max={rule.max} defaultValue={given.value ?? ''} hint={rule.max < 1e6 ? S('edit.range', { low: rule.min, high: rule.max }) : undefined} />}
        <Select label={S('edit.class')} name={`${key}.class`} defaultValue={given.class || ''} options={[['', S('edit.choose')], ...CLASSES.map((c) => [c, S(`cls.${c}`)])]} />
        <div className="col-span-2"><Input label={S('edit.source')} name={`${key}.source`} maxLength={300} defaultValue={given.source || ''} placeholder={S('edit.sourceHint')} /></div>
        {given.date && <input type="hidden" name={`${key}.date`} value={given.date} />}
        {given.currency && <input type="hidden" name={`${key}.currency`} value={given.currency} />}
      </fieldset>);
  });
}

function KindText({ entry, kind, texts }) {
  const { S, kind: words } = useStudioTexts(texts);
  const w = words(kind);
  const special = { BILL_ONLY: 'billOnly', ENABLER: 'enabler', DESCRIBED_ONLY: 'notModelled' }[entry?.status];
  return (
    <>
      <p className="text-ui text-fg-primary">{w.how}</p>
      {special && <p className="border-l-2 border-status-warning pl-3 text-ui text-fg-primary">{S(`edit.${special}`)}</p>}
      <div><h3 className="text-caption font-semibold text-fg-secondary">{S('edit.limits')}</h3><ul className="mt-1 list-disc space-y-1 pl-5 text-ui text-fg-secondary">{w.limits.map((l) => <li key={l}>{l}</li>)}</ul></div>
    </>
  );
}

export function MeasureDrawer({ measure, isNew, inputs, plan, library, context, texts, onClose, onApply, onRemove }) {
  const { S, kind, facility, reason } = useStudioTexts(texts);
  const entry = library[measure.kind];
  const words = kind(measure.kind);
  const candidate = plan.result?.candidates.find((c) => c.id === measure.id);
  const { sources, inputs: rules } = context.library;
  const keys = entry ? [...entry.inputs.filter((k) => !COMMON.includes(k)), ...entry.inputs.filter((k) => COMMON.includes(k))] : [];
  const submit = (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    onApply({ values: { ...measure.values, ...Object.fromEntries(keys.map((k) => [k, undefined])), ...readAssumptions(e.currentTarget, keys) }, order_year: Number(form.get('order_year')), use: form.get('use') });
  };
  const from = (id) => (Array.isArray(sources) ? sources.find((s) => s.id === id) : sources[id]);
  return (
    <Dialog side="right" onClose={onClose} title={words.name} subtitle={facility(measure.facility_id)} data-measure-drawer={measure.kind}
      footer={<>{!isNew && <Button variant="destructive" onClick={onRemove}>{S('edit.remove')}</Button>}{keys.length > 0 && <Apply>{isNew ? S('measures.add') : S('edit.apply')}</Apply>}</>}>
      <div className="space-y-6">
        {candidate && !candidate.eligible && <ul role="note" className="list-disc space-y-1 border-l-2 border-status-danger py-1 pl-7 text-ui text-fg-primary">{candidate.reasons.map((r, i) => <li key={`${r.code}${r.key || i}`}>{reason(r)}</li>)}</ul>}
        <EvidenceSection title={S('edit.how')}><KindText entry={entry} kind={measure.kind} texts={texts} /></EvidenceSection>
        {keys.length > 0 && (
          <EvidenceSection title={S('edit.inputs')}>
            <form id={FORM} onSubmit={submit} className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <Select label={S('edit.use')} name="use" defaultValue={measure.use} options={['optional', 'required', 'off'].map((u) => [u, S(`edit.${u}`)])} />
                <Select label={S('edit.orderYear')} name="order_year" defaultValue={measure.order_year} options={Array.from({ length: inputs.years }, (_, n) => [n + 1, String(inputs.first_year + n)])} />
              </div>
              <AssumptionFields keys={keys} rules={rules} values={measure.values} texts={texts} />
            </form>
          </EvidenceSection>)}
        <EvidenceSection title={S('portfolio.proof')}>
          <FactList>{['option', 'boundary', 'instruments', 'normalise'].map((k) => <Fact key={k} wide label={S(`portfolio.${k}`)}>{words.mv[k]}</Fact>)}</FactList>
        </EvidenceSection>
        {entry?.sources.length > 0 && (
          <EvidenceSection title={S('edit.sources')}>
            <ul className="space-y-1.5 text-ui">{entry.sources.map(from).filter(Boolean).map((s) => <li key={s.url || s.title}><a href={s.url} target="_blank" rel="noopener noreferrer" className="text-accent underline underline-offset-4">{s.title}</a></li>)}</ul>
            <p className="text-caption text-fg-muted">{S('edit.notReviewed')}</p>
          </EvidenceSection>)}
      </div>
    </Dialog>
  );
}

export function SiteDrawer({ site, inputs, context, texts, onClose, onApply }) {
  const { S } = useStudioTexts(texts);
  const rules = { ...context.library.facility_inputs, ...Object.fromEntries(PRICES.map((k) => [k, { unit: 'money', min: 0, max: 1e6 }])) };
  const gas = site.gas_m3.some(Boolean);
  const groups = [['prices', gas ? PRICES : PRICES.filter((k) => k !== 'price_gas')], ['electricity', ELECTRIC], ...(gas ? [['steam', STEAM]] : []), ['place', PLACE]];
  const keys = groups.flatMap(([, k]) => k);
  return (
    <Dialog side="right" onClose={onClose} title={S('edit.siteTitle', { facility: site.name })} subtitle={S('edit.siteNote')} footer={<Apply>{S('edit.apply')}</Apply>} data-site-drawer>
      <form id={FORM} onSubmit={(e) => { e.preventDefault(); onApply({ ...Object.fromEntries(Object.entries(inputs.sites[site.id] || {}).filter(([k]) => !keys.includes(k))), ...readAssumptions(e.currentTarget, keys) }); }} className="space-y-6">
        {groups.map(([id, k]) => <EvidenceSection key={id} title={S(`edit.${id}`)}><AssumptionFields keys={k} rules={rules} values={inputs.sites[site.id]} texts={texts} /></EvidenceSection>)}
      </form>
    </Dialog>
  );
}

export function EconomyDrawer({ inputs, context, texts, onClose, onApply }) {
  const { S } = useStudioTexts(texts);
  const [basis, setBasis] = useState(inputs.rate_basis);
  const keys = Object.keys(context.economy).filter((k) => k !== 'inflation_pct' || basis === 'nominal');
  const rules = Object.fromEntries(Object.entries(context.economy).map(([k, [min, max]]) => [k, { unit: '%', min, max }]));
  return (
    <Dialog side="right" onClose={onClose} title={S('edit.economyTitle')} subtitle={S('edit.economyNote')} footer={<Apply>{S('edit.apply')}</Apply>} data-economy-drawer>
      <form id={FORM} onSubmit={(e) => { e.preventDefault(); onApply({ rate_basis: basis, economy: readAssumptions(e.currentTarget, keys) }); }} className="space-y-4">
        <Select label={S('edit.rateBasis')} value={basis} onChange={(e) => setBasis(e.target.value)} options={['real', 'nominal'].map((b) => [b, S(`edit.${b}`)])} />
        <AssumptionFields keys={keys} rules={rules} values={inputs.economy} texts={texts} />
      </form>
    </Dialog>
  );
}

export function LibraryDrawer({ context, sites, texts, onClose, onPick }) {
  const { S, kind } = useStudioTexts(texts);
  const [facility, setFacility] = useState(sites[0]?.id);
  const groups = [...new Set(context.library.measures.map((m) => m.category))];
  return (
    <Dialog side="right" onClose={onClose} title={S('edit.addTitle')} subtitle={S('edit.addNote')} data-library>
      <div className="space-y-6">
        <Select label={S('edit.addTo')} value={facility} onChange={(e) => setFacility(e.target.value)} options={sites.map((s) => [s.id, s.name])} />
        {groups.map((g) => (
          <EvidenceSection key={g} title={S(`category.${g}`)}>
            <ul className="space-y-4">{context.library.measures.filter((m) => m.category === g).map((m) => (
              <li key={m.id} data-library-entry={m.id} className="space-y-2">
                <details><summary className="min-h-[44px] cursor-pointer content-center text-ui font-semibold text-fg-primary sm:min-h-8">{kind(m.id).name}</summary><div className="mt-1 space-y-2 pl-4"><KindText entry={m} kind={m.id} texts={texts} /></div></details>
                {m.status !== 'DESCRIBED_ONLY' && <Button size="sm" onClick={() => onPick(m.id, facility)}>{S('edit.addThis', { name: kind(m.id).name })}</Button>}
              </li>))}</ul>
          </EvidenceSection>))}
      </div>
    </Dialog>
  );
}

/** Every number of a plan with its evidence, for the drawer and the printed document. */
export function AssumptionTable({ inputs, texts }) {
  const { S, name, facility, unitFor } = useStudioTexts(texts);
  const rows = [
    ...Object.entries(inputs.economy).map(([k, v]) => [S('document.economy'), k, v]),
    ...Object.entries(inputs.sites).flatMap(([s, values]) => Object.entries(values).map(([k, v]) => [facility(s), k, v])),
    ...inputs.measures.flatMap((m) => Object.entries(m.values).filter(([, v]) => v).map(([k, v]) => [name(m.id), k, v])),
  ].map(([where, key, v], i) => ({ id: i, where, key, v }));
  const shown = (key, v) => (key === 'operation' ? S(`operation.${v.value}`) : ['export_allowed', 'attributes_kept'].includes(key) ? S(v.value ? 'edit.yes' : 'edit.no')
    : `${Number(v.value).toLocaleString('en-US')} ${v.currency || unitFor(key)}`.trim());
  // A source that many values share is written once, below the table.
  const sources = [...new Set(rows.map((r) => `${r.v.source}${r.v.date ? `, ${r.v.date}` : ''}`))];
  return (
    <div className="space-y-3">
      <Table caption={S('asTable', { what: S('document.assumptions') })} rows={rows} columns={[
        { key: 'where', label: S('document.where') }, { key: 'key', label: S('document.assumption'), render: (r) => S(`input.${r.key}`) },
        { key: 'value', label: S('document.value'), align: 'right', render: (r) => <span className="tabular-nums">{shown(r.key, r.v)}</span> },
        { key: 'class', label: S('document.evidence'), render: (r) => S(`cls.${r.v.class}`) },
        { key: 'source', label: S('document.source'), align: 'right', render: (r) => <span className="tabular-nums">{sources.indexOf(`${r.v.source}${r.v.date ? `, ${r.v.date}` : ''}`) + 1}</span> }]} />
      <h3 className="text-ui font-semibold text-fg-primary">{S('document.sources')}</h3>
      <ol className="list-decimal space-y-1 break-words pl-6 text-ui text-fg-secondary">{sources.map((s) => <li key={s}>{s}</li>)}</ol>
    </div>
  );
}

export function AssumptionsDrawer({ inputs, texts, onClose }) {
  const { S } = useStudioTexts(texts);
  return <Dialog side="right" onClose={onClose} title={S('basis.show')} subtitle={S('edit.notReviewed')} data-assumptions><AssumptionTable inputs={inputs} texts={texts} /></Dialog>;
}
