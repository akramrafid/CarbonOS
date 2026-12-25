// Every chart says what it shows, in which unit, for which period, and where the figures come from.

/** `source`: one sentence naming the calculation or the record behind the figures. */
export function ChartFrame({ title, unit, period, source, legend, children, ...rest }) {
  return (
    <figure className="min-w-0 space-y-3" {...rest}>
      <figcaption className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <span className="text-ui font-semibold text-fg-primary">{title}</span>
        <span className="text-caption text-fg-muted">{[period, unit].filter(Boolean).join(' · ')}</span>
      </figcaption>
      {legend}
      {children}
      {source && <p className="text-caption text-fg-muted">{source}</p>}
    </figure>
  );
}
