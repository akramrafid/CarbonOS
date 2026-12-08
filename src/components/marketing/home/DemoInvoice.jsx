'use client';

import React from 'react';

const formatKwh = (value) => `${Number(value).toLocaleString('en-US')} kWh`;

// Row positions share FIELD_BOXES coordinates (percent of the page) so evidence highlights land on the right line.
function Row({ box, label, value, strong = false }) {
  return (
    <div
      className="absolute flex items-center justify-between gap-3 px-2"
      style={{ top: `${box.top}%`, left: `${box.left}%`, width: `${box.width}%`, height: `${box.height}%` }}
    >
      <span className="text-[10px] font-medium uppercase tracking-wider text-fg-muted sm:text-[11px]">{label}</span>
      <span className={`font-mono tabular-nums text-fg-primary ${strong ? 'text-sm font-bold sm:text-base' : 'text-xs sm:text-[13px]'}`}>
        {value}
      </span>
    </div>
  );
}

/**
 * The fictional source document. Always rendered on paper (Editorial Ivory tokens) in both themes, watermarked,
 * with evidence boxes drawn over the fields the current stage reads.
 */
export default function DemoInvoice({ invoice, labels, fieldLabels, fieldBoxes, highlight, showLabels, wholeDocument, scanning, note }) {
  return (
    <figure className="flex flex-col gap-3">
      <div
        data-theme="light"
        data-demo-document="invoice"
        className={`light relative aspect-[4/5] w-full overflow-hidden rounded-md border bg-bg-surface text-fg-primary shadow-[0_24px_60px_-28px_rgb(0_0_0/0.55)] transition-[box-shadow,border-color] duration-300 ${
          wholeDocument ? 'border-accent ring-2 ring-accent/40' : 'border-border-strong/50'
        }`}
      >
        <span
          aria-hidden="true"
          className="pointer-events-none absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 -rotate-[24deg] select-none font-display text-[22vw] font-extrabold uppercase tracking-tight text-fg-primary/[0.04] sm:text-[9rem]"
        >
          Demo
        </span>

        <div className="absolute inset-x-[6%] top-[4%] flex items-start justify-between gap-3 border-b border-border-strong/40 pb-3">
          <div className="min-w-0">
            <p className="truncate font-mono text-[10px] font-semibold uppercase tracking-wider text-fg-muted">{labels.issuer}</p>
            <p className="truncate text-xs font-semibold text-fg-primary sm:text-sm">{invoice.issuer}</p>
            <p className="mt-2 font-display text-lg font-extrabold leading-none text-fg-primary sm:text-xl">{labels.title}</p>
          </div>
          <div className="shrink-0 text-right font-mono text-[10px] leading-relaxed text-fg-secondary">
            <p>{invoice.documentId}</p>
            <p>
              {labels.issued} {invoice.issued}
            </p>
          </div>
        </div>

        <Row box={fieldBoxes.account} label={labels.account} value={invoice.account} />
        <Row box={fieldBoxes.period} label={labels.period} value={`${invoice.periodStart} → ${invoice.periodEnd}`} />

        <div className="absolute inset-x-[6%] top-[35%] grid gap-1.5 text-[11px] sm:text-xs">
          <p>
            <span className="text-fg-muted">{labels.customer}: </span>
            <span className="font-medium">{invoice.customer}</span>
          </p>
          <p>
            <span className="text-fg-muted">{labels.site}: </span>
            <span className="font-medium">{invoice.site}</span>
          </p>
          <p>
            <span className="text-fg-muted">{labels.meter}: </span>
            <span className="font-mono">{invoice.meter}</span>
          </p>
        </div>

        <Row box={fieldBoxes.previous} label={labels.previous} value={formatKwh(invoice.previousReadingKwh)} />
        <Row box={fieldBoxes.current} label={labels.current} value={formatKwh(invoice.currentReadingKwh)} />
        <div className="absolute inset-x-[6%] top-[65%] border-t border-border-strong/40" aria-hidden="true" />
        <Row box={fieldBoxes.units} label={labels.units} value={formatKwh(invoice.unitsKwh)} strong />

        <p className="absolute inset-x-[6%] bottom-[4%] border-t border-dashed border-border-strong/50 pt-2 text-[10px] leading-snug text-fg-muted">
          {labels.footer}
        </p>

        {highlight.map((field) => {
          const box = fieldBoxes[field];
          return (
            <span
              key={field}
              data-evidence-box={field}
              className="cos-evidence-box pointer-events-none absolute"
              style={{ top: `${box.top - 0.6}%`, left: `${box.left - 1.2}%`, width: `${box.width + 2.4}%`, height: `${box.height + 1.2}%` }}
            >
              {showLabels && (
                <span className="absolute -top-[1.35rem] left-0 whitespace-nowrap rounded-sm bg-accent px-1.5 py-0.5 font-mono text-[10px] font-semibold text-fg-inverse">
                  {fieldLabels[field]}
                </span>
              )}
            </span>
          );
        })}

        {scanning && <span aria-hidden="true" className="cos-scanline pointer-events-none absolute inset-0" />}
      </div>
      <figcaption className="text-xs text-fg-muted">{note}</figcaption>
    </figure>
  );
}
