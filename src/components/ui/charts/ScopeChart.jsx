'use client';

// Emissions by scope, one bar per row (a period, a facility, or the whole inventory). It is a real table: every value
// the service returned is printed beside its bar, so nothing depends on colour, hovering or eyesight.
// Bar lengths are drawn from those values; no total is added up here. A row's `total` is the service's own figure.
import { ChartFrame } from './ChartFrame';

export const SCOPE_META = {
  scope1: { fill: 'bg-scope-1', mark: '1' },
  scope2: { fill: 'bg-scope-2', mark: '2' },
  scope3: { fill: 'bg-scope-3', mark: '3' },
};

export function ScopeKey({ id, children }) {
  return <span className="inline-flex items-center gap-1.5 whitespace-nowrap"><span aria-hidden="true" className={`h-2.5 w-2.5 shrink-0 rounded-sm ${SCOPE_META[id].fill}`} />{children}</span>;
}

/**
 * scopes: [{ id: 'scope1' | 'scope2' | 'scope3', label }]
 * rows:   [{ id, label, note?, values: { scope1: number | null, … }, total?: number | null, none? }]
 * format: (value) => string; `none` is the wording for a value nobody recorded; a row can have its own.
 */
export function ScopeChart({ title, unit, period, source, rowLabel, totalLabel, barLabel, scopes, rows, format, none, synthetic, ...rest }) {
  const drawn = (row) => scopes.map((s) => Math.max(0, row.values[s.id] ?? 0));
  const longest = Math.max(...rows.map((row) => drawn(row).reduce((a, b) => a + b, 0)), 0);
  return (
    <ChartFrame title={title} unit={unit} period={period} source={[synthetic, source].filter(Boolean).join(' ')} {...rest}>
      <table role="table" className="block w-full text-left text-ui md:table">
        <caption className="sr-only">{title}{unit ? `, ${unit}` : ''}</caption>
        <thead role="rowgroup" className="max-md:sr-only">
          <tr role="row" className="text-caption text-fg-secondary">
            <th role="columnheader" scope="col" className="py-1.5 pr-4 font-medium">{rowLabel}</th>
            <th role="columnheader" scope="col" className="w-2/5 min-w-[7rem] py-1.5 pr-4 font-medium"><span className="sr-only">{barLabel}</span></th>
            {scopes.map((s) => <th key={s.id} role="columnheader" scope="col" className="py-1.5 pl-3 text-right font-medium"><ScopeKey id={s.id}>{s.label}</ScopeKey></th>)}
            {totalLabel && <th role="columnheader" scope="col" className="py-1.5 pl-3 text-right font-medium">{totalLabel}</th>}
          </tr>
        </thead>
        <tbody role="rowgroup" className="block md:table-row-group">
          {rows.map((row) => (
            <tr key={row.id} role="row" data-chart-row={row.id} className="grid grid-cols-2 gap-x-4 gap-y-1 border-t border-border-subtle py-3 md:table-row md:py-0">
              <th role="rowheader" scope="row" className="col-span-2 font-medium text-fg-primary md:py-3 md:pr-4">
                {row.label}{row.note && <span className="block text-caption font-normal text-fg-muted">{row.note}</span>}
              </th>
              <td role="cell" className="col-span-2 md:py-3 md:pr-4 md:align-middle">
                <span aria-hidden="true" className="flex h-5 gap-0.5">
                  {longest > 0 && scopes.map((s) => (row.values[s.id] > 0 ? (
                    <span key={s.id} data-scope={s.id} title={`${s.label}: ${format(row.values[s.id])} ${unit}`} className={`h-full min-w-px first:rounded-l-sm last:rounded-r-sm ${SCOPE_META[s.id].fill}`} style={{ width: `${(row.values[s.id] / longest) * 100}%` }} />
                  ) : null))}
                </span>
              </td>
              {scopes.map((s) => (
                <td key={s.id} role="cell" className="flex justify-between gap-2 tabular-nums text-fg-primary max-md:col-span-2 md:table-cell md:py-3 md:pl-3 md:text-right">
                  <span aria-hidden="true" className="text-fg-secondary md:hidden"><ScopeKey id={s.id}>{s.label}</ScopeKey></span>
                  {row.values[s.id] === null || row.values[s.id] === undefined ? <span className="whitespace-nowrap text-fg-secondary">{row.none || none}</span> : format(row.values[s.id])}
                </td>
              ))}
              {totalLabel && (
                <td role="cell" className="flex justify-between gap-2 font-semibold tabular-nums text-fg-primary max-md:col-span-2 md:table-cell md:py-3 md:pl-3 md:text-right">
                  <span aria-hidden="true" className="font-normal text-fg-secondary md:hidden">{totalLabel}</span>
                  {row.total === null || row.total === undefined ? <span className="whitespace-nowrap font-normal text-fg-secondary">{row.none || none}</span> : format(row.total)}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </ChartFrame>
  );
}
