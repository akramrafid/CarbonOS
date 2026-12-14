'use client';

// Where each extracted value sits on its page, drawn in the extractor's own coordinate space (never rescaled). With a
// backdrop, the server-rendered page image fills that same space, so each box sits on the words it was read from.
// Selecting a value in the table highlights its region; selecting a region selects the value.
import { useTranslation } from 'react-i18next';
import { regionsForPage } from './evidenceModel';

const STYLE = {
  verified: { fill: 'rgb(var(--color-accent-default-rgb) / 0.22)', stroke: 'var(--color-accent-default)', dash: 'none' },
  awaiting: { fill: 'transparent', stroke: 'var(--color-viz-amber-soft)', dash: '4 3' },
  rejected: { fill: 'transparent', stroke: 'var(--color-border-strong)', dash: '2 3' },
};

export default function SourceRegionMap({ values, page, pages, onPageChange, selectedId, onSelect, backdrop = null }) {
  const { t } = useTranslation();
  const outline = regionsForPage(values, page);
  const { regions } = outline;
  const width = backdrop ? backdrop.width : outline.width;
  const height = backdrop ? backdrop.height : outline.height;
  const pageOptions = backdrop ? Array.from({ length: backdrop.pageCount }, (_, i) => i + 1) : pages;
  const label = backdrop
    ? t('workspace.evidence.pageImageLabel', { page, count: regions.length, defaultValue: `Page ${page} of the original document, ${regions.length} source regions marked` })
    : t('workspace.evidence.regionMapLabel', { count: regions.length, defaultValue: `${regions.length} source regions on this page` });
  return (
    <figure className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-fg-secondary">
        <figcaption className="font-mono uppercase tracking-wider">{t('workspace.evidence.regionMap', 'Source regions')} · {t('workspace.evidence.page', 'page')} {page}</figcaption>
        {pageOptions.length > 1 && (
          <label className="flex items-center gap-2">
            <span>{t('workspace.evidence.page', 'page')}</span>
            <select value={page} onChange={(e) => onPageChange(Number(e.target.value))} className="rounded border border-border-subtle bg-bg-canvas px-2 py-1 text-xs text-fg-primary">
              {pageOptions.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
          </label>
        )}
      </div>
      <div className="relative overflow-hidden rounded-lg border border-border-subtle bg-bg-canvas" style={{ aspectRatio: `${width} / ${height}` }}>
        <svg viewBox={`0 0 ${width} ${height}`} className="h-full w-full" role="img" aria-label={label} data-page-image={backdrop ? page : undefined}>
          {backdrop && <image href={backdrop.url} x="0" y="0" width={width} height={height} preserveAspectRatio="none" />}
          {regions.map((r) => {
            const [x0, y0, x1, y1] = r.bbox;
            const style = STYLE[r.state];
            const selected = r.id === selectedId;
            return (
              <rect
                key={r.id}
                x={x0}
                y={y0}
                width={Math.max(x1 - x0, 6)}
                height={Math.max(y1 - y0, 6)}
                rx="2"
                fill={style.fill}
                stroke={selected ? 'var(--color-fg-primary)' : style.stroke}
                strokeWidth={selected ? 3 : 1.5}
                strokeDasharray={selected ? 'none' : style.dash}
                className="cursor-pointer"
                onClick={() => onSelect(r.id)}
                data-region={r.id}
                data-selected={selected || undefined}
              />
            );
          })}
        </svg>
      </div>
      <p className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-fg-secondary">
        <span><span aria-hidden="true" className="mr-1 inline-block h-2.5 w-2.5 rounded-sm border border-accent bg-accent/25" />{t('workspace.evidence.legendVerified', 'Confirmed by a person')}</span>
        <span><span aria-hidden="true" className="mr-1 inline-block h-2.5 w-2.5 rounded-sm border border-dashed border-status-warning" />{t('workspace.evidence.legendAwaiting', 'Awaiting review')}</span>
        <span><span aria-hidden="true" className="mr-1 inline-block h-2.5 w-2.5 rounded-sm border border-dashed border-border-strong" />{t('workspace.evidence.legendRejected', 'Rejected')}</span>
      </p>
    </figure>
  );
}
