'use client';

// The plan in detail: its measures and what each adds, the cost of a tonne, and the years. All figures are the service's.
import { Tabs } from '../../../../components/ui/Tabs';
import { ColumnChart } from '../../../../components/ui/charts/ColumnChart';
import { TimeChart } from '../../../../components/ui/charts/TimeChart';
import { formatQuantity } from '../../../../lib/format';
import { useState } from 'react';
import { Button, Panel, Table } from '../ui';
import { about, entersAt, percent, tonnes, yearRows } from './studioModel';
import { useStudioTexts } from './texts';

const Num = ({ children }) => <span className="tabular-nums">{children}</span>;
const Folded = ({ label, children }) => (
  <details><summary className="min-h-[44px] cursor-pointer content-center text-ui font-medium text-accent sm:min-h-8">{label}</summary><div className="mt-2">{children}</div></details>
);

/** Why the service did not take a measure, from its own figures. */
export function whyNot(c, { result, alone, kinds, library, S, cash, name, reason }) {
  if (c.use === 'off') return S('portfolio.whyOff');
  if (!c.eligible) return c.reasons.map(reason).join(' ');
  const rivals = result.portfolio.measures.filter((id) => kinds[id].facility_id === c.facility_id && (kinds[id].kind === c.kind || library[c.kind]?.excludes.includes(kinds[id].kind)));
  if (rivals.length) return S('portfolio.whyExcluded', { names: rivals.map(name).join('; ') });
  if (alone?.avoided_kg < 0) return S('portfolio.whyRise');
  if (alone?.avoided_kg === 0) return S('portfolio.whyNothing');
  const from = entersAt(result.frontier, c.id);
  if (result.solver.objective === 'max_reduction' && from !== null && from > (result.solver.limits.budget ?? Infinity)) return S('portfolio.whyBudget', { money: cash(from) });
  return S('portfolio.whyBetter');
}

export function PortfolioView({ inputs, plan, library, texts, open }) {
  const T = useStudioTexts(texts);
  const { S, cash, name, kind, facility, undefinedOr } = T;
  const { result } = plan;
  const { curve, portfolio } = result;
  const alone = Object.fromEntries(curve.alone.map((r) => [r.id, r]));
  const kinds = Object.fromEntries(result.candidates.map((c) => [c.id, c]));
  const link = (r) => <Button variant="link" className="text-left" onClick={() => open({ measure: r.id })}>{name(r.id)}</Button>;
  const others = result.candidates.filter((c) => !c.chosen);
  return (
    <div className="space-y-8">
      <Panel title={S('portfolio.chosen')} description={portfolio.measures.length ? S('portfolio.chosenNote') : S('portfolio.empty')}>
        {portfolio.measures.length > 0 && <Table caption={S('asTable', { what: S('portfolio.chosen') })} rows={curve.in_portfolio} rowProps={(r) => ({ 'data-in-plan': r.id })} columns={[
          { key: 'id', label: S('portfolio.measure'), render: link },
          { key: 'facility', label: S('portfolio.facility'), render: (r) => facility(r.facility_id) },
          { key: 'order', label: S('portfolio.order'), align: 'right', render: (r) => <Num>{inputs.first_year - 1 + (kinds[r.id]?.order_year ?? 1)}</Num> },
          { key: 'capex', label: S('portfolio.cost'), align: 'right', render: (r) => <Num>{cash(r.capex, true)}</Num> },
          { key: 'alone', label: S('portfolio.alone'), align: 'right', render: (r) => <Num>{tonnes(alone[r.id].avoided_kg)}</Num> },
          { key: 'in', label: S('portfolio.inPlan'), align: 'right', render: (r) => <Num>{tonnes(r.avoided_kg)}</Num> }]} />}
      </Panel>
      {curve.interactions.length > 0 && (
        <Panel title={S('portfolio.interactions')} description={S('portfolio.interactionsNote', { alone: tonnes(curve.sum_alone_kg), together: tonnes(curve.together_kg) })} data-interactions={curve.interactions.length}>
          <ul className="grid gap-x-8 gap-y-2 text-ui sm:grid-cols-2">{curve.interactions.slice(0, 8).map((o) => (
            <li key={o.a + o.b} className="border-t border-border-subtle pt-2"><span className="text-fg-primary">{S('portfolio.overlap', { a: name(o.a), b: name(o.b) })}</span>
              <span className="block text-caption tabular-nums text-fg-secondary">{S(o.overlap_kg > 0 ? 'portfolio.overlapKg' : 'portfolio.helps', { t: tonnes(Math.abs(o.overlap_kg)) })}</span></li>))}</ul>
        </Panel>)}
      {others.length > 0 && (
        <Panel title={S('portfolio.others')}>
          <Table caption={S('asTable', { what: S('portfolio.others') })} rows={others} rowProps={(c) => ({ 'data-not-in-plan': c.id })} columns={[
            { key: 'id', label: S('portfolio.measure'), render: link },
            { key: 'facility', label: S('portfolio.facility'), render: (c) => facility(c.facility_id) },
            { key: 'cost', label: S('portfolio.cost'), align: 'right', render: (c) => <Num>{cash(alone[c.id]?.capex, true) ?? '—'}</Num> },
            { key: 'why', label: S('portfolio.why'), render: (c) => whyNot(c, { ...T, result, alone: alone[c.id], kinds, library }) }]} />
        </Panel>)}
      <Panel title={S('portfolio.alternatives')}>
        <Table caption={S('asTable', { what: S('portfolio.alternatives') })} rowKey="name" rows={result.alternatives} columns={[
          { key: 'name', label: S('portfolio.plan'), render: (a) => <>{S(`portfolio.${a.name}`)}{a.same_as_chosen && <span className="block text-caption text-fg-muted">{S('portfolio.same')}</span>}</> },
          { key: 'n', label: S('measures.title'), align: 'right', render: (a) => a.measures.length },
          { key: 'capex', label: S('hero.capex'), align: 'right', render: (a) => <Num>{cash(a.capex, true)}</Num> },
          { key: 'year', label: S('hero.change', { year: inputs.limits.target_year }), align: 'right', render: (a) => <Num>{percent(a.target_year.change_on_base_pct)}</Num> },
          { key: 'avoided', label: 'tCO₂e', align: 'right', render: (a) => <Num>{tonnes(a.avoided_kg)}</Num> },
          { key: 'npv', label: S('hero.npv'), align: 'right', render: (a) => <Num>{cash(a.npv)}</Num> },
          { key: 'payback', label: S('hero.payback'), align: 'right', render: (a) => undefinedOr(a.payback, (v) => S('yearsN', { count: v.toFixed(1) })) }]} />
      </Panel>
      {result.mv_plan.length > 0 && (
        <Panel title={S('portfolio.proof')} description={S('portfolio.proofNote')} data-mv-plan={result.mv_plan.length}>
          <Folded label={S('portfolio.proofShow')}>
            <Table caption={S('asTable', { what: S('portfolio.proof') })} rows={result.mv_plan} columns={[{ key: 'id', label: S('portfolio.measure'), render: (m) => name(m.id) },
              ...['option', 'boundary', 'instruments', 'normalise'].map((k) => ({ key: k, label: S(`portfolio.${k}`), render: (m) => kind(m.kind).mv[k] }))]} />
          </Folded>
        </Panel>)}
    </div>
  );
}

export function CurveView({ inputs, plan, texts, open }) {
  const { S, cash, name, facility, undefinedOr } = useStudioTexts(texts);
  const [how, setHow] = useState('alone');
  const { curve, portfolio } = plan.result;
  const chosen = new Set(portfolio.measures);
  const rows = how === 'alone' ? curve.alone : [...curve.in_portfolio].sort((a, b) => (a.cost_per_tonne.value ?? Infinity) - (b.cost_per_tonne.value ?? Infinity));
  const drawn = rows.filter((r) => r.cost_per_tonne.value !== null && r.avoided_kg > 0);
  const rest = rows.filter((r) => !drawn.includes(r));
  const swatch = (strong, text) => <li className="inline-flex items-center gap-2"><span aria-hidden="true" className={`h-3 w-3 rounded-sm ${strong ? 'bg-accent' : 'border border-fg-muted bg-fg-muted/20'}`} />{text}</li>;
  return (
    <div className="space-y-5">
      <Tabs size="sm" label={S('curve.view')} activeTab={how} onChange={setHow} tabs={[{ id: 'alone', label: S('curve.alone') }, { id: 'sequence', label: S('curve.sequence') }]} />
      <p className="max-w-prose text-ui text-fg-secondary">{S(`curve.${how}Note`)} {S('curve.ranking')}</p>
      <ColumnChart title={S('curve.title')} unit={S('curve.unit', { currency: inputs.currency })} source={[S('curve.source'), rest.length > 0 && S('curve.noBar', { names: rest.map((r) => name(r.id)).join('; ') })].filter(Boolean).join(' ')} summary={S('curve.table')} data-cost-curve={how}
        legend={<ul className="flex flex-wrap gap-x-5 text-caption text-fg-secondary">{swatch(true, S('curve.inPlan'))}{how === 'alone' && swatch(false, S('curve.notInPlan'))}</ul>}
        columns={drawn.map((r) => ({ id: r.id, size: r.avoided_kg, value: r.cost_per_tonne.value, strong: chosen.has(r.id), row: r }))} format={(v) => formatQuantity(v)} onSelect={(c) => open({ measure: c.id })}
        describe={({ row }) => S('curve.reading', { name: name(row.id), facility: facility(row.facility_id), cost: cash(row.cost_per_tonne.value), tonnes: tonnes(row.avoided_kg) })}>
        <Folded label={S('curve.table')}>
          <Table caption={S('curve.table')} rows={rows} rowProps={(r) => ({ 'data-cost-row': r.id })} columns={[
            { key: 'id', label: S('portfolio.measure'), render: (r) => <>{name(r.id)}{how === 'alone' && chosen.has(r.id) && <span className="block text-caption text-fg-muted">{S('curve.inPlan')}</span>}</> },
            { key: 'cost', label: S('curve.unit', { currency: inputs.currency }), align: 'right', render: (r) => <Num>{undefinedOr(r.cost_per_tonne, (v) => about(v))}</Num> },
            { key: 'kg', label: 'tCO₂e', align: 'right', render: (r) => <Num>{tonnes(r.avoided_kg)}</Num> },
            { key: 'net', label: S('hero.npv'), align: 'right', render: (r) => <Num>{cash(-r.net_cost)}</Num> }]} />
        </Folded>
      </ColumnChart>
    </div>
  );
}

export function YearsView({ inputs, plan, texts }) {
  const { S } = useStudioTexts(texts);
  const { result } = plan;
  const { path, cash: flow } = result.portfolio;
  const rows = yearRows(result);
  const year = (m) => m.slice(0, 4);
  const millions = (v) => formatQuantity(Number((v / 1e6).toFixed(2)));
  const when = (c) => (c.moment === 0 ? S('time.today', { year: c.year }) : S('time.end', { year: c.year }));
  return (
    <div className="space-y-10">
      <TimeChart title={S('time.title')} unit="tCO₂e" rows={rows} scope={0} source={`${S('time.source')} ${result.base_year.origin === 'FICTIONAL_DEMONSTRATION' ? S('fictional') : ''}`} monthText={year} format={(v, exact) => (exact ? formatQuantity(v) : about(v))}
        words={{ recorded: S('time.recorded'), estimate: S('time.withPlan'), baseline: S('time.without'), goal: S('time.goal'), today: S('time.start'), axis: (from) => S('time.axis', { from }) }} summary={S('time.summary', { count: rows.length })}
        describe={(r) => (r.value !== undefined ? S('time.readingBase', { year: year(r.month), value: about(r.value) }) : S('time.reading', { year: year(r.month), with: about(r.estimate), without: about(r.baseline) }))}>
        <Folded label={S('time.table')}>
          <Table caption={S('time.table')} rowKey="year" rows={path} columns={[
            { key: 'year', label: S('year') },
            { key: 'scenario', label: `${S('time.scenario')} (t)`, align: 'right', render: (y) => <Num>{tonnes(y.scenario_kg)}</Num> }, { key: 'reference', label: `${S('time.reference')} (t)`, align: 'right', render: (y) => <Num>{tonnes(y.reference_kg)}</Num> },
            { key: 's1', label: `${S('base.scope1')} (t)`, align: 'right', render: (y) => <Num>{tonnes(y.scope1_kg)}</Num> }, { key: 's2', label: `${S('base.scope2_location')} (t)`, align: 'right', render: (y) => <Num>{tonnes(y.scope2_location_kg)}</Num> },
            { key: 'p', label: S('time.purchased'), align: 'right', render: (y) => <Num>{about(y.purchased)}</Num> }, { key: 'g', label: S('time.gas'), align: 'right', render: (y) => <Num>{about(y.gas_m3)}</Num> },
            { key: 'u', label: S('time.selfUsed'), align: 'right', render: (y) => <Num>{about(y.self_used)}</Num> }, { key: 'e', label: S('time.exported'), align: 'right', render: (y) => <Num>{about(y.exported)}</Num> }]} />
          <p className="mt-2 text-caption text-fg-muted">{S('time.exportNote')}</p>
        </Folded>
      </TimeChart>
      <ColumnChart title={S('time.cash')} unit={S('time.cashUnit', { currency: inputs.currency })} source={S('time.cashSource')} summary={S('time.cashTable')} format={(v) => formatQuantity(v / 1e6)} data-cash
        legend={<ul className="flex flex-wrap gap-x-5 text-caption text-fg-secondary"><li className="inline-flex items-center gap-2"><span aria-hidden="true" className="h-3 w-3 rounded-sm bg-accent" />{S('time.net')}</li><li className="inline-flex items-center gap-2"><span aria-hidden="true" className="h-0.5 w-5 bg-fg-secondary" />{S('time.sum')}</li></ul>}
        columns={flow.map((c) => ({ id: String(c.moment), value: c.net, strong: true, row: c, mark: String(c.moment === 0 ? c.year : `’${String(c.year).slice(2)}`) }))} line={flow.map((c) => c.cumulative)}
        describe={({ row }) => `${when(row)}: ${S('time.net')} ${millions(row.net)}, ${S('time.sum')} ${millions(row.cumulative)}`}>
        <Folded label={S('time.cashTable')}>
          <Table caption={S('time.cashTable')} rowKey="moment" rows={flow} columns={[{ key: 'when', label: S('time.moment'), render: when },
            ...[['investment', 'investment'], ['replacement', 'replacement'], ['yearly', 'saving'], ['net', 'net'], ['cumulative', 'sum']].map(([k, label]) => ({ key: k, label: S(`time.${label}`), align: 'right', render: (c) => <Num>{millions(c[k])}</Num> }))]} />
        </Folded>
      </ColumnChart>
    </div>
  );
}
