'use client';

// What the reader decides: which measures may be used, how much may be spent, and what counts as better.
import { Plus } from '../../../../components/ui/icons';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { Button, Input, Select } from '../ui';
import { entersAt, updateLimits, updateMeasure } from './studioModel';
import { useStudioTexts } from './texts';

const Heading = ({ children, note }) => (
  <div className="flex flex-wrap items-baseline justify-between gap-x-3">
    <h2 className="text-h3 font-bold text-fg-primary">{children}</h2>{note && <p className="text-caption tabular-nums text-fg-secondary">{note}</p>}
  </div>
);

/** A number field that changes the plan when the reader leaves it or presses Enter, not with every digit. */
function NumberInput({ value, onCommit, ...props }) {
  const commit = (e) => {
    const text = e.target.value.trim();
    const number = text === '' ? null : Number(text);
    if (number !== value && (text === '' || Number.isFinite(number)) && e.target.validity.valid) onCommit(number);
  };
  return <Input key={String(value)} type="number" inputMode="decimal" defaultValue={value ?? ''} onBlur={commit} onKeyDown={(e) => { if (e.key === 'Enter') commit(e); }} {...props} />;
}

export function LimitsPane({ inputs, setInputs, texts, periods }) {
  const { S, cash } = useStudioTexts(texts);
  const { limits } = inputs;
  const set = (patch) => setInputs((i) => updateLimits(i, patch));
  const last = inputs.first_year + inputs.years - 1;
  return (
    <section aria-label={S('limits.title')} className="space-y-3 max-xl:grid max-xl:gap-3 max-xl:space-y-0 sm:max-xl:grid-cols-2">
      <div className="max-xl:col-span-full"><Heading>{S('limits.title')}</Heading></div>
      <Select label={S('limits.objective')} value={inputs.objective} onChange={(e) => setInputs((i) => ({ ...i, objective: e.target.value }))}
        options={['max_reduction', 'min_cost', 'reach_target'].map((id) => [id, S(`limits.${id}`)])} />
      <NumberInput label={`${S('limits.budget')} (${inputs.currency})`} hint={limits.budget === null ? S('limits.noBudget') : cash(limits.budget, true)} min="0" step="any" value={limits.budget} onCommit={(budget) => set({ budget })} />
      <div className="grid grid-cols-2 gap-3">
        <NumberInput label={S('limits.target')} min="0" max="100" step="any" value={limits.target_pct} onCommit={(v) => set({ target_pct: v })} />
        <Select label={S('limits.targetYear')} value={limits.target_year} onChange={(e) => set({ target_year: Number(e.target.value) })}
          options={Array.from({ length: inputs.years }, (_, n) => [inputs.first_year + n, String(inputs.first_year + n)])} />
      </div>
      <details className="group max-xl:col-span-full">
        <summary className="min-h-[44px] cursor-pointer content-center text-ui font-medium text-accent sm:min-h-8">{S('limits.years')}, {S('limits.basis')}</summary>
        <div className="mt-2 space-y-3">
          <Select label={S('base.choose')} value={inputs.period_id || ''} onChange={(e) => setInputs((i) => ({ ...i, period_id: e.target.value }))} options={periods.map((p) => [p.id, p.name])} />
          <Select label={S('limits.basis')} value={inputs.basis} onChange={(e) => setInputs((i) => ({ ...i, basis: e.target.value }))} options={['location', 'market'].map((id) => [id, S(`limits.${id}`)])} />
          <Select label={S('limits.years')} value={inputs.years} options={[5, 10, 15, 20, 25, 30].concat(inputs.years).filter((v, i, all) => all.indexOf(v) === i).sort((a, b) => a - b).map((n) => [n, S('yearsN', { count: n })])}
            onChange={(e) => { const years = Number(e.target.value); setInputs((i) => ({ ...i, years, limits: { ...i.limits, target_year: Math.min(i.limits.target_year, i.first_year + years - 1) } })); }} />
          <NumberInput label={`${S('limits.yearly')} (${inputs.currency})`} hint={S('limits.yearlyHint')} min="0" step="any" value={limits.yearly_budgets?.[0] ?? null} onCommit={(v) => set({ yearly_budgets: v === null ? null : [v] })} />
          <p className="text-caption text-fg-muted">{inputs.first_year}–{last}</p>
        </div>
      </details>
    </section>
  );
}

function MeasureRow({ m, candidate, frontier, budget, texts, setInputs, open }) {
  const { S, cash, name } = useStudioTexts(texts);
  const from = entersAt(frontier, m.id);
  const state = m.use === 'off' ? S('measures.off')
    : candidate && !candidate.eligible ? S('measures.notPossible', { count: candidate.reasons.length })
      : m.use === 'required' ? S('measures.required')
        : from === null ? S('measures.never') : from <= (budget ?? Infinity) ? S('measures.elsewhere') : S('measures.entersAt', { money: cash(from) });
  return (
    <li className="flex items-start gap-1 border-t border-border-subtle first:border-0" data-measure={m.id} data-chosen={candidate?.chosen || undefined}>
      <label className="flex h-11 w-9 shrink-0 cursor-pointer items-center justify-center">
        <input type="checkbox" className="h-4 w-4 accent-[rgb(var(--color-accent-default-rgb))]" checked={m.use !== 'off'} aria-label={S('measures.consider', { name: name(m.id) })}
          onChange={(e) => setInputs((i) => updateMeasure(i, m.id, { use: e.target.checked ? 'optional' : 'off' }))} />
      </label>
      <button type="button" onClick={() => open({ measure: m.id })} className="min-h-11 min-w-0 flex-1 py-2 text-left hover:bg-bg-elevated">
        <span className={`block text-ui ${candidate?.chosen ? 'font-semibold text-fg-primary' : 'text-fg-secondary'}`}>{texts.short[m.id]}</span>
        {candidate?.chosen ? <StatusChip tone="success" className="!text-caption">{m.use === 'required' ? S('measures.required') : S('measures.chosen')}</StatusChip>
          : <span className={`block text-caption ${candidate && !candidate.eligible && m.use !== 'off' ? 'text-status-danger' : 'text-fg-muted'}`}>{state}</span>}
      </button>
    </li>
  );
}

export function MeasuresPane({ inputs, setInputs, plan, sites, texts, open }) {
  const { S, kind } = useStudioTexts(texts);
  const result = plan.result;
  const candidates = Object.fromEntries((result?.candidates || []).map((c) => [c.id, c]));
  const short = Object.fromEntries(inputs.measures.map((m) => [m.id, kind(m.kind).name]));
  const chosen = result?.portfolio?.measures.length;
  return (
    <section aria-label={S('measures.title')} className="space-y-3">
      <Heading note={chosen === undefined || !plan.fresh ? null : S('measures.count', { chosen, all: inputs.measures.length })}>{S('measures.title')}</Heading>
      {inputs.measures.length === 0 && <p className="text-ui text-fg-secondary">{S('measures.none')}</p>}
      {/* A long list scrolls in its own region beside the result, so both stay in view. */}
      <div role="region" aria-label={S('asList', { what: S('measures.title') })} tabIndex={0} className="space-y-4 xl:max-h-[34rem] xl:overflow-y-auto xl:overscroll-contain xl:pr-1">
        {sites.map((site) => (
          <div key={site.id}>
            <div className="border-b border-border-strong pb-1">
              <h3 className="text-ui font-semibold text-fg-primary">{site.name}</h3>
              <Button variant="link" className="!text-caption" onClick={() => open({ site: site.id })}>{S('measures.siteInputs')}</Button>
              {!inputs.sites[site.id] && <p className="text-caption text-status-warning">{S('measures.missingSite')}</p>}
            </div>
            <ul>{inputs.measures.filter((m) => m.facility_id === site.id).map((m) => (
              <MeasureRow key={m.id} m={m} candidate={candidates[m.id]} frontier={result?.frontier} budget={inputs.limits.budget} texts={{ ...texts, short }} setInputs={setInputs} open={open} />))}</ul>
          </div>))}
      </div>
      {sites.length > 0 && <Button onClick={() => open({ library: true })} leftIcon={<Plus className="h-4 w-4" />}>{S('measures.add')}</Button>}
    </section>
  );
}
