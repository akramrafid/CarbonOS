'use client';

// The two product calculations. The form collects statements; the service calculates, and says what is missing instead of
// filling a gap. Nothing is worked out here.
import { useState } from 'react';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { EvidenceSection } from '../../../../components/ui/EvidenceDrawer';
import { esgGet, esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Panel, Table, formatQuantity, useAction } from '../ui';
import { API, useComplianceTexts } from './texts';
import { Check, RowFields, RowList, StateChip, Versions, useVersions } from './parts';

const text = (...keys) => keys.map((key) => ({ key }));
const num = (...keys) => keys.map((key) => ({ key, type: 'number' }));
const six = new Intl.NumberFormat('en-US', { maximumSignificantDigits: 6 }); // figures per tonne are small; three decimals would hide a difference
const exact = (x) => (x == null ? '—' : six.format(x));

function Problems({ result }) {
  const { C, code } = useComplianceTexts();
  if (!result.problems.length) return null;
  return (
    <div className="space-y-2" data-problems>
      <p className="text-ui font-semibold text-fg-primary">{C('calc.stops')}</p>
      <ul className="space-y-2">{result.problems.map((p, i) => (
        <li key={i} data-problem={p.code} className="border-l-2 border-status-danger py-0.5 pl-3 text-ui text-fg-primary">{code('problem', p.code)}
          {[p.process, p.good, p.precursor, p.stage, p.cn, p.country, p.activity].some(Boolean) && <span className="block text-caption text-fg-secondary">{[p.process, p.good, p.precursor, p.stage, p.cn, p.country, p.activity].filter(Boolean).join(', ')}</span>}</li>))}</ul>
    </div>);
}

/** What both calculations do with a form: load the example, calculate, save a version, open an old one. */
function useCalculation({ kind, path, start, body, period }) {
  const { C } = useComplianceTexts();
  const action = useAction();
  const list = useVersions(kind);
  const [inputs, setInputs] = useState(start);
  const [title, setTitle] = useState('');
  const [result, setResult] = useState(null);
  const change = (next) => { setInputs(next); setResult(null); }; // a result never stays beside inputs it does not belong to
  const calculate = async () => { const r = await action.run(() => esgSend('POST', `${API}/${path}/calculate`, body(inputs))); if (r) setResult(r); };
  const save = async (key) => {
    const old = (list.data?.items || []).find((v) => v.record_key === key);
    if (await action.run(() => esgSend('POST', `${API}/${path}`, { title, inputs: body(inputs), base_version: old?.version || null, ...(kind === 'CBAM' ? { record_key: key, period_id: period } : {}) }), C('calc.saved'))) list.reload();
  };
  const show = async (v) => { const r = await action.run(() => esgGet(`${API}/records/${v.id}`)); if (r) { setInputs(r.content.inputs); setTitle(r.title); setResult(r.content.result); } };
  const example = async (apply) => { const e = await action.run(() => esgGet(`${API}/demo-examples`)); if (e) { change(apply(e)); setTitle(e[path === 'cbam' ? 'cbam' : 'footprint'].title); } };
  return { action, list, inputs, change, title, setTitle, result, calculate, save, show, example };
}

function Buttons({ c, can, onSave, ready }) {
  const { C } = useComplianceTexts();
  return (
    <>
      <Notice error={c.action.error} message={c.action.message} />
      <div className="flex flex-wrap items-end gap-3">
        <Button variant="primary" loading={c.action.busy} disabled={!ready} onClick={c.calculate}>{C('calc.run')}</Button>
        {can.write && <><div className="min-w-0 flex-1 sm:max-w-sm"><Input label={C('calc.name')} value={c.title} maxLength={200} onChange={(e) => c.setTitle(e.target.value)} /></div>
          <Button disabled={!ready || !c.title || c.action.busy} onClick={onSave}>{C('calc.save')}</Button></>}
      </div>
    </>);
}

const GOOD = { name: '', cn: '', tonnes: null, source: '' };
const PRECURSOR = { name: '', cn: '', tonnes: null, country: 'BD', basis: 'default' };
const PROCESS = { name: '', direct_t: null, source: '', electricity_mwh: null, goods: [GOOD], precursors: [] };
const blankToNull = (x) => (Array.isArray(x) ? x.map(blankToNull) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, v === '' ? null : blankToNull(v)])) : x);

export function CbamView({ me, can, period, isDemo }) {
  const { C, code } = useComplianceTexts();
  const year = Math.max(2026, new Date().getFullYear());
  const c = useCalculation({ kind: 'CBAM', path: 'cbam', period, start: { year, country: 'BD', period_start: `${year}-01-01`, period_end: `${year}-12-31`, installation: { name: '', direct_t: null, source: '' }, processes: [PROCESS] },
    body: (x) => { const b = blankToNull(x); return { ...b, processes: b.processes.map((p) => ({ ...p, name: p.name || '?', goods: p.goods.map((g) => ({ ...g, cn: g.cn || '' })), precursors: (p.precursors || []).map((q) => ({ ...q, cn: q.cn || '', basis: q.basis || 'default' })) })) }; } });
  const { inputs: x, result: r } = c;
  const opt = (list) => list.map((k) => [k, C(`option.${k}`)]);
  // Asked only for the goods they matter for; the service decides again.
  const cn = (codes) => (g) => codes.test(String(g.cn || '').replace(/\s/g, ''));
  const process = [...text('name'), { key: 'direct_t', type: 'number' }, ...text('source'), ...num('electricity_mwh', 'electricity_t_per_mwh'), { key: 'electricity_kind', options: [['', '—'], ...opt(['grid_default', 'direct_link', 'purchase_agreement'])] }, ...text('electricity_source'),
    { key: 'electricity_evidence', when: (p) => ['direct_link', 'purchase_agreement'].includes(p.electricity_kind) }, ...num('heat_in_t', 'heat_out_t', 'waste_gas_in_t', 'waste_gas_out_t', 'electricity_out_t'), ...Object.entries({ n2o_included: /^(2808|3102|3105)/, pfc_included: /^7601/, co_products: /^(2814|2804)/ }).map(([key, codes]) => ({ key, type: 'check', when: (p) => p.goods.some(cn(codes)) }))];
  const good = [...text('name', 'cn'), ...num('tonnes'), ...text('source'), { key: 'clinker_share', type: 'number', when: cn(/^2523/) }, { key: 'nitrogen_kg_per_t', type: 'number', when: cn(/^(2808|2814|3102|3105)/) }, { key: 'route', options: [['', '—'], ...opt(['primary', 'secondary'])], when: cn(/^7601/) }];
  const actual = (q) => q.basis === 'actual';
  const precursor = [...text('name', 'cn'), ...num('tonnes'), ...text('country'), { key: 'basis', options: opt(['default', 'actual']) }, { key: 'direct_t_per_t', type: 'number', when: actual }, { key: 'indirect_t_per_t', type: 'number', when: actual }, { key: 'source', when: actual }];
  const key = (c.title || 'cbam').normalize('NFKD').replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 50) || 'cbam';
  return (
    <div className="space-y-8" data-cbam>
      <p className="max-w-prose border-l-2 border-status-warning py-1 pl-4 text-ui text-fg-secondary">{C('cbam.scope')}</p>
      <Panel title={C('cbam.title')} description={C('cbam.note')} actions={isDemo && <Button size="sm" onClick={() => c.example((e) => e.cbam.inputs)}>{C('example')}</Button>}>
        <RowFields value={x} onChange={c.change} fields={[...num('year'), { key: 'period_start', type: 'date' }, { key: 'period_end', type: 'date' }, { key: 'period_reason', when: (v) => v.year > 2026 }]} />
        <EvidenceSection title={C('cbam.installation')}><RowFields value={x.installation} onChange={(installation) => c.change({ ...x, installation })} fields={[...text('name'), ...num('direct_t'), ...text('source')]} /></EvidenceSection>
        <EvidenceSection title={C('cbam.processes')}>
          <RowList title={C('cbam.process')} items={x.processes} blank={PROCESS} name="name" onChange={(processes) => c.change({ ...x, processes })}>
            {(p, change) => <div className="space-y-5">
              <RowFields value={p} onChange={change} fields={process} />
              <RowList title={C('cbam.good')} items={p.goods} blank={GOOD} name="name" onChange={(goods) => change({ ...p, goods })}>{(g, set) => <RowFields value={g} onChange={set} fields={good} />}</RowList>
              <RowList title={C('cbam.precursor')} items={p.precursors || []} blank={PRECURSOR} name="name" onChange={(precursors) => change({ ...p, precursors })}>{(q, set) => <RowFields value={q} onChange={set} fields={precursor} />}</RowList>
            </div>}
          </RowList>
        </EvidenceSection>
        <Buttons c={c} can={{ write: can.write && period }} ready={x.processes.length > 0} onSave={() => c.save(key)} />
      </Panel>
      {r && (
        <Panel title={C('calc.result')} description={C('cbam.resultNote')} actions={<StateChip value={r.status} />} data-calculation={r.status}>
          <Problems result={r} />
          {r.goods.length > 0 && <Table caption={C('asTable', { what: C('cbam.goods') })} rowKey="cn" rows={r.goods} rowProps={(g) => ({ 'data-good': g.cn })} columns={[
            { key: 'good', label: C('cbam.good'), render: (g) => <><span className="font-medium">{g.good}</span><span className="block text-caption text-fg-secondary">CN {g.cn}, {C(`sector.${g.sector}`)}</span></> },
            { key: 'tonnes', label: C('form.tonnes'), align: 'right', render: (g) => exact(g.tonnes) }, { key: 'direct', label: C('cbam.direct'), align: 'right', render: (g) => exact(g.direct) }, { key: 'indirect', label: C('cbam.indirect'), align: 'right', render: (g) => exact(g.indirect) },
            { key: 'specific', label: C('cbam.specific'), align: 'right', render: (g) => <span className="font-semibold tabular-nums" data-specific>{exact(g.specific)}</span> },
            { key: 'share', label: C('cbam.fromDefaults'), align: 'right', render: (g) => `${g.default_share_pct.toFixed(1)} %` },
            { key: 'default', label: C('cbam.default'), align: 'right', render: (g) => (g.default_value ? exact(g.default_value.with_mark_up) : C('cbam.noDefault')) }]} />}
          {r.embedded_t != null && <p className="text-ui text-fg-primary">{C('cbam.total', { total: exact(r.embedded_t), own: exact(r.own_direct_t) })}</p>}
          {r.reconciliation && <p className="text-ui text-fg-secondary">{C('cbam.reconcile', { a: exact(r.reconciliation.processes_t), b: exact(r.reconciliation.installation_t), pct: r.reconciliation.difference_pct.toFixed(2), limit: r.reconciliation.limit_pct })}</p>}
          {r.notes.map((n, i) => <p key={i} className="text-ui text-fg-secondary">{code('calcNote', n.code)}{n.process && ` (${n.process})`}</p>)}
        </Panel>)}
      <Versions kind="CBAM" me={me} can={can} list={c.list} onOpen={c.show} openLabel={C('open')} />
    </div>);
}

const RULES = ['metered', 'mass', 'pieces', 'machine_hours', 'revenue'];
const STAGE = { name: '', kind: 'facility', activity_types: [], rule: 'mass', product_amount: null, facility_amount: null };

export function FootprintView({ me, can, period, facilities, types, isDemo }) {
  const { C, t } = useComplianceTexts();
  const c = useCalculation({ kind: 'FOOTPRINT', path: 'footprints', period, start: { product_id: '', product_name: '', facility_id: facilities[0]?.id || '', boundary: 'cradle_to_gate', basis: 'location', declared_unit: '', output_quantity: null, output_source: '', stages: [STAGE], cut_offs: [] },
    body: (x) => { const b = blankToNull(x); return { ...b, period_id: period, product_id: x.product_id, product_name: x.product_name, stages: b.stages.map((s) => ({ ...s, name: s.name || '?', activity_types: s.kind === 'facility' ? s.activity_types : null })), cut_offs: b.cut_offs.map((k) => ({ ...k, what: k.what || '?' })) }; } });
  const { inputs: x, result: r } = c;
  const opt = (list, group = 'option') => list.map((k) => [k, C(`${group}.${k}`)]);
  const own = (s) => s.kind === 'facility';
  const other = (s) => !own(s);
  const stage = [...text('name'), { key: 'kind', options: opt(['facility', 'material', 'transport', 'outsourced', 'waste']) }, { key: 'rule', options: opt(RULES), when: own }, { key: 'product_amount', type: 'number', when: own }, { key: 'facility_amount', type: 'number', when: own }, { key: 'allocation_source', when: own },
    { key: 'justification', when: (s) => own(s) && s.rule === 'revenue' }, { key: 'quantity', type: 'number', when: other }, { key: 'unit', when: other }, { key: 'factor', type: 'number', when: other }, { key: 'factor_source', when: other }, { key: 'evidence', options: [['', '—'], ...opt(['document', 'supplier_claim', 'not_checked'])], when: other }, ...num('uncertainty_pct')];
  const activity = (id) => t(`workspace.activity.${id}`, id);
  if (!period || !facilities.length) return <Panel title={C('footprint.title')}><p className="text-ui text-fg-secondary">{C('noPeriod')}</p></Panel>;
  return (
    <div className="space-y-8" data-footprint>
      <p className="max-w-prose border-l-2 border-status-warning py-1 pl-4 text-ui text-fg-secondary">{C('footprint.scope')}</p>
      <Panel title={C('footprint.title')} description={C('footprint.note')} actions={isDemo && <Button size="sm" onClick={() => c.example((e) => ({ ...e.footprint.inputs, facility_id: facilities.find((f) => f.name === e.footprint.facility)?.id || facilities[0].id }))}>{C('example')}</Button>}>
        <RowFields value={x} onChange={c.change} fields={[...text('product_id', 'product_name'), { key: 'facility_id', options: facilities.map((f) => [f.id, f.name]) }, { key: 'boundary', label: 'product_boundary', options: opt(['cradle_to_gate', 'gate_to_gate'], 'boundary') }, { key: 'basis', label: 'electricity_basis', options: opt(['location', 'market']) },
          ...text('declared_unit'), ...num('output_quantity'), ...text('output_source')]} />
        <EvidenceSection title={C('footprint.stages')}>
          <RowList title={C('footprint.stage')} items={x.stages} blank={STAGE} name="name" onChange={(stages) => c.change({ ...x, stages })}>
            {(s, change) => <>
              <RowFields value={s} onChange={change} fields={stage} />
              {own(s) && <fieldset><legend className="text-caption font-medium text-fg-secondary">{C('footprint.activities')}</legend><div className="grid gap-x-4 sm:grid-cols-2 lg:grid-cols-3">
                {[...new Set([...types.map((a) => a.activity_type), ...(s.activity_types || [])])].map((id) => <Check key={id} label={activity(id)} checked={(s.activity_types || []).includes(id)} onChange={(e) => change({ ...s, activity_types: e.target.checked ? [...(s.activity_types || []), id] : s.activity_types.filter((y) => y !== id) })} />)}</div></fieldset>}
            </>}
          </RowList>
        </EvidenceSection>
        <EvidenceSection title={C('footprint.cutOffs')}><RowList title={C('footprint.cutOff')} items={x.cut_offs || []} blank={{ what: '', reason: '' }} name="what" onChange={(cut_offs) => c.change({ ...x, cut_offs })}>{(k, set) => <RowFields value={k} onChange={set} fields={text('what', 'reason')} />}</RowList></EvidenceSection>
        <Buttons c={c} can={can} ready={Boolean(x.product_id && x.product_name)} onSave={() => c.save(x.product_id)} />
      </Panel>
      {r && (
        <Panel title={C('calc.result')} description={C('footprint.resultNote')} actions={<StateChip value={r.status} />} data-calculation={r.status}>
          <Problems result={r} />
          {r.per_unit_kg != null && <>
            <p className="font-display text-h2 font-bold tabular-nums text-fg-primary" data-per-unit>{exact(r.per_unit_kg)} <span className="text-ui font-medium text-fg-secondary">kg CO₂e / {r.declared_unit}</span></p>
            <Table caption={C('asTable', { what: C('footprint.stages') })} rowKey="stage" rows={r.rows} columns={[{ key: 'stage', label: C('footprint.stage') }, { key: 'kind', label: C('form.kind'), render: (s) => C(`option.${s.kind}`) }, { key: 'rule', label: C('form.rule'), render: (s) => (s.rule ? C(`option.${s.rule}`) : '—') },
              { key: 'share_pct', label: C('footprint.share'), align: 'right', render: (s) => (s.share_pct == null ? '—' : `${s.share_pct.toFixed(1)} %`) }, { key: 'kg', label: 'kg CO₂e', align: 'right', render: (s) => formatQuantity(Math.round(s.kg)) }, { key: 'part', label: C('footprint.part'), align: 'right', render: (s) => `${s.part_pct.toFixed(1)} %` }]} />
          </>}
          {r.reconciliation?.length > 0 && <Table caption={C('asTable', { what: C('footprint.reconcile') })} rowKey="stage" rows={r.reconciliation} columns={[{ key: 'stage', label: C('footprint.reconcile') }, ...['facility_kg', 'product_kg', 'rest_kg'].map((k) => ({ key: k, label: C(`footprint.${k}`), align: 'right', render: (s) => formatQuantity(Math.round(s[k])) })),
            { key: 'others', label: C('footprint.others'), render: (s) => <StatusChip tone={s.others_stated ? 'info' : 'waiting'}>{C(s.others_stated ? 'footprint.othersStated' : 'footprint.othersMissing')}</StatusChip> }]} />}
          {r.uncertainty && <p className="text-ui text-fg-secondary">{C(`footprint.uncertainty${r.uncertainty.status === 'STATED' ? '' : 'Missing'}`, { pct: r.uncertainty.uncertainty_pct?.toFixed(1) })}</p>}
          {r.unchecked_kg > 0 && <p className="text-ui text-fg-secondary">{C('footprint.unchecked', { kg: formatQuantity(Math.round(r.unchecked_kg)) })}</p>}
        </Panel>)}
      <Versions kind="FOOTPRINT" me={me} can={can} list={c.list} onOpen={c.show} openLabel={C('open')} />
    </div>);
}
