// The product's table. Wide tables scroll inside their own region; on a phone each row becomes a labelled block instead
// (`stack`), and the roles below keep it a table for a screen reader when its display changes.

// Up and down go to the same control in the neighbouring row, so a long table is not one long chain of Tab stops.
function moveBetweenRows(e) {
  if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
  const row = e.target.matches('button, a') && e.target.closest('tr');
  const next = row && (e.key === 'ArrowDown' ? row.nextElementSibling : row.previousElementSibling)?.querySelectorAll('button, a');
  if (!next?.length) return;
  e.preventDefault();
  (next[[...row.querySelectorAll('button, a')].indexOf(e.target)] || next[0]).focus();
}

/** columns: [{ key, label, render?, align?: 'right', hideLabel? }] */
export function DataTable({ caption, columns, rows, rowKey = 'id', narrow = false, stack = !narrow, stickyFirstColumn = false, tall = false, rowProps }) {
  const cell = (c, i) => `${c.align === 'right' ? 'sm:text-right' : ''} ${stickyFirstColumn && i === 0 ? 'sm:sticky left-0 z-[1] bg-bg-surface' : ''}`;
  const block = stack ? 'max-sm:block' : '';
  return (
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <div role="region" aria-label={caption} tabIndex={0} onKeyDown={moveBetweenRows} className={`overflow-x-auto touch-pan-x rounded-surface border border-border-subtle bg-bg-surface ${tall ? 'sm:max-h-[72vh] sm:overflow-y-auto' : ''}`}>
      <table role="table" className={`w-full text-left text-ui ${block} ${narrow ? '' : stack ? 'sm:min-w-[600px]' : 'min-w-[600px]'}`}>
        <caption className="sr-only">{caption}</caption>
        <thead role="rowgroup" className={stack ? 'max-sm:sr-only' : ''}>
          <tr role="row">
            {columns.map((c, i) => (
              <th key={c.key} role="columnheader" scope="col" className={`whitespace-nowrap border-b border-border-subtle bg-bg-elevated px-3 py-2.5 text-caption font-semibold text-fg-secondary first:pl-4 last:pr-4 ${tall ? 'sm:sticky top-0 z-[2]' : ''} ${cell(c, i)}`}>
                {c.hideLabel ? <span className="sr-only">{c.label}</span> : c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody role="rowgroup" className={block}>
          {rows.map((r) => (
            <tr key={r[rowKey]} role="row" {...rowProps?.(r)} className={`border-b border-border-subtle align-top last:border-0 hover:bg-bg-elevated/60 ${stack ? 'max-sm:block max-sm:py-2' : ''}`}>
              {columns.map((c, i) => (
                <td key={c.key} role="cell" className={`px-3 py-2.5 text-fg-primary first:pl-4 last:pr-4 ${stack ? 'max-sm:flex max-sm:justify-between max-sm:gap-4 max-sm:px-4 max-sm:py-1' : ''} ${stack && (c.hideLabel || !c.label) ? 'max-sm:justify-end sm:py-1 sm:align-middle' : ''} ${cell(c, i)}`}>
                  {stack && c.label && !c.hideLabel && <span aria-hidden="true" className="shrink-0 text-caption text-fg-muted sm:hidden">{c.label}</span>}
                  <div className={stack ? 'min-w-0 max-sm:text-right' : ''}>{c.render ? c.render(r) : r[c.key] ?? '—'}</div>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
