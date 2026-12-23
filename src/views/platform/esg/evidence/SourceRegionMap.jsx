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
// The page image is white paper in both themes, so the frames on it need dark colours in both.
const ON_PAPER = { verified: 'rgb(21 101 52)', awaiting: 'rgb(180 83 9)', rejected: 'rgb(82 82 91)', selected: 'rgb(0 0 0)' };
const SPACE = 2.5; // between the characters and the frame, in page units

export default function SourceRegionMap({ values, page, pages, onPageChange, selectedId, onSelect, backdrop = null, highlightRegion = null, plain = false }) {
  const { t } = useTranslation();
  const outline = regionsForPage(values, page);
  const { regions } = outline;
  const activeHighlight = highlightRegion && Array.isArray(highlightRegion.bbox) && highlightRegion.bbox.length === 4 && Number(highlightRegion.page) === page
    ? highlightRegion.bbox.map(Number)
    : null;
  const width = backdrop ? backdrop.width : Math.max(outline.width, activeHighlight ? activeHighlight[2] : 0);
  const height = backdrop ? backdrop.height : Math.max(outline.height, activeHighlight ? activeHighlight[3] : 0);
  const pageOptions = backdrop ? Array.from({ length: backdrop.pageCount }, (_, i) => i + 1) : pages;
  const label = plain ? `${t('workspace.evidence.documentPane')}, ${t('workspace.evidence.page')} ${page}` : backdrop
    ? t('workspace.evidence.pageImageLabel', { page, count: regions.length, defaultValue: `Page ${page} of the original document, ${regions.length} source regions marked` })
    : t('workspace.evidence.regionMapLabel', { count: regions.length, defaultValue: `${regions.length} source regions on this page` });
  return (
    <figure className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2 text-caption text-fg-secondary">
        <figcaption>{plain ? '' : `${t('workspace.evidence.regionMap')} · `}{t('workspace.evidence.page')} {page}</figcaption>
        {pageOptions.length > 1 && (
          <label className="flex items-center gap-2">
            <span>{t('workspace.evidence.page', 'page')}</span>
            <select value={page} onChange={(e) => onPageChange(Number(e.target.value))} className="rounded border border-border-subtle bg-bg-canvas px-2 py-1 text-caption text-fg-primary">
              {pageOptions.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
          </label>
        )}
      </div>
      <div className="relative overflow-hidden rounded-control border border-border-subtle bg-bg-canvas" style={{ aspectRatio: `${width} / ${height}` }}>
        <svg viewBox={`0 0 ${width} ${height}`} className="h-full w-full" role="img" aria-label={label} data-page-image={backdrop ? page : undefined}>
          {backdrop && <image href={backdrop.url} x="0" y="0" width={width} height={height} preserveAspectRatio="none" />}
          {regions.map((r) => {
            const [x0, y0, x1, y1] = r.bbox;
            const style = STYLE[r.state];
            const selected = r.id === selectedId;
            return (
              <rect
                key={r.id}
                x={x0 - SPACE}
                y={y0 - SPACE}
                width={Math.max(x1 - x0, 6) + 2 * SPACE}
                height={Math.max(y1 - y0, 6) + 2 * SPACE}
                rx="2"
                fill={style.fill}
                stroke={backdrop ? ON_PAPER[selected ? 'selected' : r.state] : selected ? 'var(--color-fg-primary)' : style.stroke}
                strokeWidth={selected ? 2 : 1.2}
                strokeDasharray={selected ? 'none' : style.dash}
                className="cursor-pointer"
                onClick={() => onSelect(r.id)}
                data-region={r.id}
                data-selected={selected || undefined}
              />
            );
          })}
          {activeHighlight && (
            <rect
              x={activeHighlight[0] - SPACE}
              y={activeHighlight[1] - SPACE}
              width={Math.max(activeHighlight[2] - activeHighlight[0], 6) + 2 * SPACE}
              height={Math.max(activeHighlight[3] - activeHighlight[1], 6) + 2 * SPACE}
              rx="2"
              fill="rgb(var(--color-accent-default-rgb) / 0.14)"
              stroke={backdrop ? ON_PAPER.selected : 'var(--color-fg-primary)'}
              strokeWidth={2.5}
              strokeDasharray="6 3"
              data-suggestion-highlight
            />
          )}
        </svg>
      </div>
      {!plain && <p className="flex flex-wrap gap-x-4 gap-y-1 text-caption text-fg-secondary">
        <span><span aria-hidden="true" className="mr-1 inline-block h-2.5 w-2.5 rounded-sm border border-accent bg-accent/25" />{t('workspace.evidence.legendVerified', 'Confirmed by a person')}</span>
        <span><span aria-hidden="true" className="mr-1 inline-block h-2.5 w-2.5 rounded-sm border border-dashed border-status-warning" />{t('workspace.evidence.legendAwaiting', 'Awaiting review')}</span>
        <span><span aria-hidden="true" className="mr-1 inline-block h-2.5 w-2.5 rounded-sm border border-dashed border-border-strong" />{t('workspace.evidence.legendRejected', 'Rejected')}</span>
      </p>}
    </figure>
  );
}
