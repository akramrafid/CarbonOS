'use client';

// One assumption at a time lower or higher: what the plan is then worth, and whether another plan would be better.
import { StatusChip } from '../../../../components/ui/StatusChip';
import { LoadingState } from '../../../../components/ui/States';
import { Failure, Panel, Table } from '../ui';
import { influence, tonnes } from './studioModel';
import { useStudioTexts } from './texts';

export default function WhatIfView({ cases, inputs, texts }) {
  const { S, cash, name } = useStudioTexts(texts);
  if (cases.error && cases.fresh) return <Failure error={cases.error} onRetry={cases.retry} />;
  if (!cases.fresh || cases.result?.status !== 'CALCULATED') return <LoadingState label={S('whatif.loading')} rows={8} />;
  const { result } = cases;
  const { central, rows } = influence(result);
  const joint = Object.fromEntries(result.cases.filter((c) => c.side === 'together').map((c) => [c.name, c]));
  const from = Math.min(...rows.map((r) => r.from));
  const to = Math.max(...rows.map((r) => r.to));
  const x = (v) => (to > from ? ((v - from) / (to - from)) * 100 : 50);
  const side = (c) => (c ? <span className="tabular-nums">{cash(c.npv)}</span> : '—');
  const { robust } = result;
  return (
    <div className="space-y-8" data-whatif={result.unstable ? 'depends' : 'steady'}>
      <Panel title={S('whatif.title')} description={S('whatif.note')}>
        <p className="text-ui font-medium text-fg-primary">{S(result.unstable ? 'whatif.tension' : 'whatif.steady')}</p>
        <Table caption={S('whatif.chart', { currency: inputs.currency })} rows={rows} rowProps={(r) => ({ 'data-case': r.id })} columns={[
          { key: 'id', label: S('whatif.assumption'), render: (r) => S(`whatif.names.${r.id}`) },
          { key: 'bar', label: S('whatif.bar'), render: (r) => (
            <span aria-hidden="true" className="relative block h-6 w-36 sm:w-full sm:min-w-[12rem]">
              <span className="absolute inset-x-0 top-1/2 border-t border-border-subtle" />
              <span className="absolute inset-y-1 min-w-0.5 rounded-sm bg-accent" style={{ left: `${x(r.from)}%`, width: `${x(r.to) - x(r.from)}%` }} />
              <span className="absolute inset-y-0 w-0.5 bg-fg-primary ring-1 ring-bg-surface" style={{ left: `${x(central.npv)}%` }} />
            </span>) },
          { key: 'low', label: S('whatif.low'), align: 'right', render: (r) => side(r.low) }, { key: 'high', label: S('whatif.high'), align: 'right', render: (r) => side(r.high) },
          { key: 'kept', label: S('whatif.stays'), render: (r) => <StatusChip tone={!r.fits ? 'danger' : r.kept ? 'success' : 'waiting'}>{S(!r.fits ? 'whatif.breaks' : r.kept ? 'whatif.same' : 'whatif.other')}</StatusChip> }]} />
        <p className="text-caption text-fg-muted">{S('whatif.chart', { currency: inputs.currency })}, {S('whatif.central', { money: cash(central.npv) })}</p>
        <dl className="grid gap-4 text-ui sm:grid-cols-2">{[['all_unfavourable', 'unfavourable'], ['all_favourable', 'favourable']].map(([id, key]) => (
          <div key={id} className="border-t border-border-subtle pt-2"><dt className="text-fg-secondary">{S(`whatif.${key}`)}</dt><dd className="tabular-nums text-fg-primary">{cash(joint[id].npv)}, {tonnes(joint[id].avoided_kg)} tCO₂e</dd></div>))}</dl>
      </Panel>
      <Panel title={S('whatif.stability')} description={S('whatif.note').split('.').slice(1, 2).join('.').trim() + '.'}>
        <ul className="grid gap-x-8 gap-y-2 text-ui sm:grid-cols-2">{result.stability.map((r) => (
          <li key={r.id} className="flex items-baseline justify-between gap-3 border-t border-border-subtle pt-2"><span className={r.chosen ? 'font-medium text-fg-primary' : 'text-fg-secondary'}>{name(r.id)}</span><span className="shrink-0 tabular-nums text-fg-secondary">{S('whatif.times', { times: r.times_best, of: r.of })}</span></li>))}</ul>
      </Panel>
      <Panel title={S('whatif.robust')} data-robust={robust.same_as_chosen}>
        <p className="max-w-prose text-ui text-fg-secondary">{robust.same_as_chosen ? S('whatif.robustSame', { compared: robust.compared })
          : S('whatif.robustOther', { names: robust.measures.map(name).join('; '), chosen: robust.chosen_limits_broken_in, other: robust.limits_broken_in })}</p>
      </Panel>
    </div>
  );
}
