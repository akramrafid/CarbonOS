'use client';

// The answer: which measures, what they change and what they cost, and the budget control on the curve of all best plans.
// While the control moves, the page shows the step of that curve which the budget pays for. The service worked each step
// out as a complete plan, so the figures stay real during the movement; the full answer follows and replaces them.
import Link from 'next/link';
import { sectionHref } from '../../../../config/workspaceSections';
import { MetricValue } from '../../../../components/ui/Metric';
import { StepFlow } from '../../../../components/ui/StepFlow';
import { ChartFrame } from '../../../../components/ui/charts/ChartFrame';
import { axis } from '../../../../components/ui/charts/timeScale';
import { formatQuantity } from '../../../../lib/format';
import { Button, Failure, Table } from '../ui';
import { LoadingState } from '../../../../components/ui/States';
import { about, budgetScale, changes, influence, onlyBudgetDiffers, percent, stepFor, tonnes, updateLimits } from './studioModel';
import { useStudioTexts } from './texts';

// "59.95 million BDT": the number large, the rest small.
const split = (money) => ({ value: money.slice(0, money.indexOf(' ')), unit: money.slice(money.indexOf(' ') + 1) });
const LEDGER = ['BASE_PERIOD_INCOMPLETE', 'NO_RECORDS'];
const PERIODS = ['NO_CALCULATION', 'CALCULATION_OUT_OF_DATE', 'CALCULATION_BLOCKED', 'BASE_PERIOD_NOT_A_YEAR'];

function Refusal({ result, inputs, sites, texts, open }) {
  const { S, reason } = useStudioTexts(texts);
  const has = (codes) => result.reasons.some((r) => codes.includes(r.code));
  const infeasible = result.status === 'INFEASIBLE';
  const economy = ['discount_pct', 'growth_pct', 'grid_change_pct', 'price_change_pct'].every((k) => inputs.economy[k]);
  const steps = [
    ['s1', !has([...LEDGER, ...PERIODS]), has(LEDGER) ? <Link className="font-medium text-accent underline underline-offset-4" href={sectionHref('ledger')}>{S('refused.ledger')}</Link> : has(PERIODS) ? <Link className="font-medium text-accent underline underline-offset-4" href={sectionHref('periods')}>{S('refused.periods')}</Link> : null],
    ['s2', economy, <Button key="b" size="sm" onClick={() => open({ economy: true })}>{S('basis.change')}</Button>],
    ['s3', sites.length > 0 && sites.every((s) => inputs.sites[s.id]), sites[0] && <Button key="b" size="sm" onClick={() => open({ site: (sites.find((s) => !inputs.sites[s.id]) || sites[0]).id })}>{S('basis.change')}</Button>],
    ['s4', inputs.measures.length > 0, <Button key="b" size="sm" onClick={() => open({ library: true })}>{S('measures.add')}</Button>],
  ];
  return (
    <div data-refused={result.status} className="space-y-5">
      <div role="status" className="border-l-2 border-status-warning py-1 pl-4">
        <h2 className="text-h3 font-bold text-fg-primary">{S(infeasible ? 'infeasible.title' : 'refused.title')}</h2>
        {!infeasible && <p className="mt-1 text-ui text-fg-secondary">{S('refused.body')}</p>}
        <ul className="mt-2 list-disc space-y-1 pl-5 text-ui text-fg-primary">{result.reasons.map((r, i) => <li key={`${r.code}${r.key || ''}${i}`} data-reason={r.code}>{reason(r)}</li>)}</ul>
      </div>
      {!infeasible && <StepFlow label={S('refused.steps')} steps={steps.map(([id, done, action], i) => ({ id, title: S(`refused.${id}`), state: done ? 'done' : steps.findIndex((s) => !s[1]) === i ? 'current' : 'todo', action: done ? null : action }))} />}
    </div>
  );
}

function BudgetCurve({ frontier, inputs, setInputs, texts }) {
  const { S, cash } = useStudioTexts(texts);
  const { max, step } = budgetScale(frontier);
  const { budget } = inputs.limits;
  const at = Math.min(budget ?? max, max);
  const now = stepFor(frontier, budget);
  const scale = axis([0, frontier.at(-1).avoided_kg / 1000]);
  const x = (v) => (Math.min(v, max) / max) * 100;
  const y = (kg) => 100 - (kg / 1000 / scale.max) * 100;
  const line = frontier.map((s, i) => `${i ? `H${x(s.capex)}V${y(s.avoided_kg)}` : `M${x(s.capex)} ${y(s.avoided_kg)}`}`).join('') + 'H100';
  const reading = (s) => (s ? S('budget.reading', { money: cash(budget ?? s.capex), count: s.measures.length, tonnes: tonnes(s.avoided_kg) }) : S('budget.nothing'));
  return (
    <ChartFrame title={S('budget.title')} unit={S('budget.axis', { years: inputs.years })} source={inputs.objective === 'max_reduction' ? S('budget.source') : S('budget.otherGoal')} data-budget-curve>
      <div className="flex gap-2">
        <div aria-hidden="true" className="relative h-36 w-12 shrink-0 text-right text-caption tabular-nums text-fg-muted sm:h-44">
          {scale.ticks.map((v) => <span key={v} className="absolute right-0 -translate-y-1/2" style={{ top: `${100 - (v / scale.max) * 100}%` }}>{formatQuantity(v)}</span>)}
        </div>
        <div className="min-w-0 flex-1">
          <div role="img" aria-label={S('budget.chart', { steps: frontier.length, max: cash(frontier.at(-1).capex) })} className="relative h-36 text-accent sm:h-44">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-0 h-full w-full overflow-visible">
              {scale.ticks.map((v) => <path key={v} d={`M0 ${100 - (v / scale.max) * 100}H100`} className="text-border-subtle" fill="none" stroke="currentColor" vectorEffect="non-scaling-stroke" />)}
              <path d={`${line}V100H0Z`} fill="currentColor" opacity="0.1" />
              <path d={line} fill="none" stroke="currentColor" strokeWidth="2" vectorEffect="non-scaling-stroke" />
              <path d={`M${x(at)} 0V100`} className="text-fg-secondary" fill="none" stroke="currentColor" strokeWidth="1" vectorEffect="non-scaling-stroke" />
            </svg>
            {now && <span aria-hidden="true" data-budget-point className="absolute h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full bg-current ring-2 ring-bg-canvas" style={{ left: `${x(at)}%`, top: `${y(now.avoided_kg)}%` }} />}
          </div>
          {/* The browser's own slider under the curve; its thumb stands below the point it chooses. */}
          <input type="range" min="0" max={max} step={step} value={at} aria-label={S('budget.slider')} aria-valuetext={reading(now)} data-budget-slider
            onChange={(e) => { const v = Number(e.target.value); setInputs((i) => updateLimits(i, { budget: v })); }}
            className="cos-range -mx-2.5 block h-11 w-[calc(100%+1.25rem)] cursor-pointer" />
          <div aria-hidden="true" className="-mt-1 flex justify-between text-caption tabular-nums text-fg-muted"><span>0</span><span>{cash(max, true)}</span></div>
        </div>
      </div>
      <details>
        <summary className="min-h-[44px] cursor-pointer content-center text-ui font-medium text-accent sm:min-h-8">{S('budget.table')}</summary>
        <div className="mt-2 max-h-72 overflow-y-auto">
          <Table caption={S('budget.table')} narrow rowKey="capex" rows={frontier} columns={[
            { key: 'capex', label: S('hero.capex'), align: 'right', render: (s) => <span className="tabular-nums">{cash(s.capex, true)}</span> },
            { key: 'n', label: S('measures.title'), align: 'right', render: (s) => s.measures.length },
            { key: 'avoided_kg', label: 'tCO₂e', align: 'right', render: (s) => <span className="tabular-nums">{tonnes(s.avoided_kg)}</span> },
            { key: 'npv', label: S('hero.npv'), align: 'right', render: (s) => <span className="tabular-nums">{cash(s.npv)}</span> }]} />
        </div>
      </details>
    </ChartFrame>
  );
}

function Target({ target, texts }) {
  const { S, cash } = useStudioTexts(texts);
  if (!target) return null;
  const pct = about(target.pct);
  const key = target.reached ? 'targetReached' : target.needed === null ? 'targetImpossible' : 'targetMissed';
  return <p data-target={key} className="text-ui text-fg-secondary">{S(`hero.${key}`, { pct, year: target.year, money: cash(target.needed), largest: percent(target.largest_change_pct) })}</p>;
}

export default function Outcome({ inputs, setInputs, plan, cases, sites, texts, open }) {
  const { S, cash, name, undefinedOr } = useStudioTexts(texts);
  if (plan.error && plan.fresh) return <Failure error={plan.error} onRetry={plan.retry} />;
  const { result } = plan;
  if (!result) return <LoadingState label={S('working')} rows={6} />;
  if (!result.portfolio) {
    return (
      <div aria-busy={!plan.fresh} className={`space-y-8 ${plan.fresh ? '' : 'opacity-60'}`}>
        <Refusal result={result} inputs={inputs} sites={sites} texts={texts} open={open} />
        {result.frontier.length > 1 && <BudgetCurve frontier={result.frontier} inputs={inputs} setInputs={setInputs} texts={texts} />}
      </div>);
  }

  const p = result.portfolio;
  const step = !plan.fresh && onlyBudgetDiffers(plan.inputs, inputs) ? stepFor(result.frontier, inputs.limits.budget) : null;
  const live = plan.fresh || step;
  const shown = step || { capex: p.capex, avoided_kg: p.avoided_kg, npv: p.npv, change_on_base_pct: p.target_year.change_on_base_pct, measures: p.measures };
  const moved = changes(step ? p.measures : plan.before, shown.measures);
  const { budget } = inputs.limits;
  const figure = (f, show) => (f.value === null ? { value: null, missing: undefinedOr(f) } : show(f.value));
  const strongest = cases.fresh && cases.result?.status === 'CALCULATED' ? influence(cases.result).rows.slice(0, 3) : null;
  const overlaps = result.curve.interactions.slice(0, 3);
  const goal = inputs.objective === 'max_reduction' ? (budget === null ? S('hero.noBudget') : S('hero.forBudget', { money: cash(budget, true) })) : S(`hero.for_${inputs.objective}`);
  return (
    <div className="space-y-6" aria-busy={!plan.fresh} data-plan-fresh={plan.fresh}>
      <div className={live ? '' : 'opacity-50 transition-opacity duration-micro'}>
        <p className="text-ui text-fg-secondary">{goal}</p>
        <h2 className="font-display text-h2 font-bold text-fg-primary" data-plan-answer>{S('hero.answer', { chosen: shown.measures.length, all: inputs.measures.length })}</h2>
        <div className="mt-4 grid items-end gap-x-8 gap-y-3 sm:grid-cols-[auto_minmax(0,1fr)]">
          <MetricValue size="hero" label={S('hero.change', { year: inputs.limits.target_year })} value={percent(shown.change_on_base_pct)?.replace(' %', '')} unit="%" missing="—" note={S('hero.againstBase')} data-hero="change" />
          <div className={plan.fresh ? 'pb-1' : 'pb-1 opacity-40'}><Target target={result.target} texts={texts} /></div>
        </div>
        <div className="mt-5 grid grid-cols-2 gap-x-6 gap-y-5 border-t border-border-subtle pt-4 sm:grid-cols-3">
          <MetricValue label={S('hero.capex')} {...split(cash(shown.capex, true))} data-hero="capex" />
          <MetricValue label={S('hero.avoided', { years: inputs.years })} value={tonnes(shown.avoided_kg)} unit="tCO₂e" data-hero="avoided" />
          <MetricValue label={S('hero.npv')} {...split(cash(shown.npv))} note={<span className="block text-caption text-fg-muted">{S('hero.npvNote', { rate: about(result.money_basis.real_discount_rate * 100) })}</span>} data-hero="npv" />
          {/* These three are not on the budget curve, so they wait for the full answer. */}
          <MetricValue className={plan.fresh ? '' : 'opacity-40'} label={S('hero.payback')} {...figure(p.payback, (v) => ({ value: S('yearsN', { count: v.toFixed(1) }) }))} data-hero="payback" />
          <MetricValue className={plan.fresh ? '' : 'opacity-40'} label={S('hero.irr')} {...figure(p.irr, (v) => ({ value: about(v * 100), unit: '%' }))} data-hero="irr" />
          <MetricValue className={plan.fresh ? '' : 'opacity-40'} label={S('hero.perTonne')} {...figure(p.cost_per_tonne, (v) => split(cash(v)))} note={p.cost_per_tonne.value < 0 && <span className="block text-caption text-fg-muted">{S('hero.negative')}</span>} data-hero="per-tonne" />
        </div>
      </div>
      <p role="status" className="min-h-5 text-ui text-fg-secondary" data-plan-status>
        {!plan.fresh ? S('working') : [moved.added.length && S('budget.added', { names: moved.added.map(name).join('; ') }), moved.removed.length && S('budget.removed', { names: moved.removed.map(name).join('; ') })].filter(Boolean).join('. ') || S('upToDate')}
      </p>
      <BudgetCurve frontier={result.frontier} inputs={inputs} setInputs={setInputs} texts={texts} />
      <p className="text-caption text-fg-muted">{S('hero.proof', { count: formatQuantity(result.solver.combinations) })}</p>
      <p className="border-l-2 border-status-warning py-0.5 pl-3 text-ui text-fg-primary" data-planning-label>{S('planning')}</p>
      <div className={`grid gap-x-8 gap-y-5 border-t border-border-subtle pt-5 sm:grid-cols-2 ${plan.fresh ? '' : 'opacity-50'}`}>
        <section aria-label={S('whatif.most')} className="space-y-2" data-most={strongest ? 'ready' : 'waiting'}>
          <h3 className="text-ui font-semibold text-fg-primary">{S('whatif.most')}</h3>
          {strongest ? <><ol className="space-y-1.5 text-ui text-fg-secondary">{strongest.map((r) => <li key={r.id}>{S(`whatif.names.${r.id}`)}<span className="block text-caption tabular-nums">{S('hero.npv')}: {cash(r.from)} – {cash(r.to)}</span></li>)}</ol></>
            : <p className="min-h-28 text-caption text-fg-muted">{S('whatif.loading')}</p>}
        </section>
        <section aria-label={S('basis.interactions')} className="space-y-2">
          <h3 className="text-ui font-semibold text-fg-primary">{S('basis.interactions')}</h3>
          {overlaps.length ? <ul className="space-y-1.5 text-ui text-fg-secondary">{overlaps.map((o) => <li key={o.a + o.b}>{S('portfolio.overlap', { a: name(o.a), b: name(o.b) })}<span className="block text-caption tabular-nums">{S(o.overlap_kg > 0 ? 'portfolio.overlapKg' : 'portfolio.helps', { t: tonnes(Math.abs(o.overlap_kg)) })}</span></li>)}</ul>
            : <p className="text-caption text-fg-muted">{S('basis.noInteractions')}</p>}
        </section>
      </div>
    </div>
  );
}
