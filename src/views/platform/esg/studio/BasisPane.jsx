'use client';

// What the plan rests on: the approved base year, how good the evidence of the assumptions is,
// and what is missing.
import { MetricValue } from '../../../../components/ui/Metric';
import { tonnes as exactTonnes } from '../../../../lib/format';
import { Button } from '../ui';
import { CLASSES, about, illustrative } from './studioModel';
import { useStudioTexts } from './texts';

const Part = ({ title, children, action, ...rest }) => (
  <section aria-label={title} className="space-y-2 border-t border-border-subtle pt-4 first:border-0 first:pt-0" {...rest}>
    <div className="flex items-baseline justify-between gap-3"><h3 className="text-ui font-semibold text-fg-primary">{title}</h3>{action}</div>
    {children}
  </section>
);

export function IllustrativeLabels({ evidence, texts, note = true }) {
  const { S } = useStudioTexts(texts);
  const { cost, engineering } = illustrative(evidence);
  if (!cost && !engineering) return null;
  const label = (id, key) => <span data-illustrative={id} className="inline-block rounded border border-status-warning/60 px-2 py-0.5 text-caption font-semibold text-status-warning">{S(key)}</span>;
  return (
    <div className="space-y-1.5">
      <p className="flex flex-wrap gap-1.5">{cost && label('cost', 'illustrativeCost')}{engineering && label('engineering', 'illustrativeEngineering')}</p>
      {note && <p className="text-caption text-fg-secondary">{S('illustrativeNote')}</p>}
    </div>
  );
}

export default function BasisPane({ inputs, plan, sites, texts, open }) {
  const { S, name, reason } = useStudioTexts(texts);
  const { result } = plan;
  if (!result) return null;
  const { base_year: year, evidence } = result;
  const scope2 = `scope2_${result.basis}`;
  const bad = result.candidates.filter((c) => !c.eligible && c.use !== 'off');
  const figure = (key, label) => {
    const kg = year.totals?.[`${key}_kg`];
    const u = year.accounting_uncertainty?.[key]?.uncertainty_pct;
    return <div className="flex flex-wrap justify-between gap-x-3" key={key}><dt className="text-fg-secondary">{label}</dt><dd className="tabular-nums text-fg-primary">{kg === null || kg === undefined ? '—' : `${exactTonnes(kg, 1)} t`}</dd><dd className="w-full text-caption text-fg-muted">{u ? S('base.uncertainty', { pct: u }) : S('base.unknown')}</dd></div>;
  };
  return (
    <aside aria-label={S('basis.title')} className="space-y-5" aria-busy={!plan.fresh}>
      <h2 className="text-h3 font-bold text-fg-primary">{S('basis.title')}</h2>
      <IllustrativeLabels evidence={evidence} texts={texts} />
      <Part title={S('base.title')} data-base-year={year.status}>
        <MetricValue label={`${year.period.name}, ${S(year.status === 'LOCKED' ? 'base.LOCKED' : 'base.OPEN')}`} value={year.totals ? exactTonnes(result.base_year_kg, 1) : null} unit="tCO₂e" missing="—" />
        {year.totals && <dl className="space-y-1.5 text-ui">{figure('scope1', S('base.scope1'))}{figure(scope2, S(`base.${scope2}`))}</dl>}
        <p className="text-caption text-fg-muted">{year.calculation_run_id && S('base.source', { run: year.calculation_run_id.slice(0, 8) })} {S('base.scope3')} {year.origin === 'FICTIONAL_DEMONSTRATION' && S('fictional')}</p>
      </Part>
      <Part title={S('basis.evidence', { count: evidence.total })} action={<Button variant="link" className="!text-caption" onClick={() => open({ assumptions: true })}>{S('basis.show')}</Button>}>
        <ul className="space-y-0.5 text-ui">{CLASSES.filter((c) => evidence.counts[c]).map((c) => <li key={c} className="flex justify-between gap-3"><span className="text-fg-secondary">{S(`cls.${c}`)}</span><span className="tabular-nums text-fg-primary">{evidence.counts[c]}</span></li>)}</ul>
        <p className="text-caption text-fg-secondary">{S(`status.${evidence.status}`)}</p>
      </Part>
      <Part title={S('basis.economy')} action={<Button variant="link" className="!text-caption" onClick={() => open({ economy: true })}>{S('basis.change')}</Button>}>
        <p className="text-ui text-fg-secondary">{S('basis.realRate')}: <span className="tabular-nums text-fg-primary">{about(result.money_basis.real_discount_rate * 100)} %</span></p>
        {sites.filter((s) => inputs.sites[s.id]).map((s) => {
          const v = inputs.sites[s.id];
          return <p key={s.id} className="text-caption text-fg-secondary">{s.name}: {[v.price_electricity && `${v.price_electricity.value} ${inputs.currency}/kWh`, v.price_gas && `${v.price_gas.value} ${inputs.currency}/m³`].filter(Boolean).join(', ')}</p>;
        })}
      </Part>
      <Part title={S('basis.problems')} data-missing={bad.length}>
        {bad.length === 0 ? <p className="text-caption text-fg-secondary">{S('basis.noProblems')}</p>
          : <ul className="space-y-2">{bad.map((c) => <li key={c.id} className="text-caption"><Button variant="link" className="!text-caption text-left" onClick={() => open({ measure: c.id })}>{name(c.id)}</Button><span className="block text-fg-secondary">{c.reasons.slice(0, 2).map(reason).join(' ')}</span></li>)}</ul>}
      </Part>
      <details className="border-t border-border-subtle pt-3">
        <summary className="min-h-[44px] cursor-pointer content-center text-ui font-semibold text-fg-primary sm:min-h-8">{S('basis.limitations')}</summary>
        <ul className="mt-1 list-disc space-y-1.5 pl-4 text-caption text-fg-secondary">{result.limitations.map((l) => <li key={l.code}>{S(`limit.${l.code}`)}</li>)}</ul>
      </details>
    </aside>
  );
}
