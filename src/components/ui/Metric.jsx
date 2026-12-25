// A figure as people read it: value, unit, and what qualifies it. The value is a finished string from the accounting
// service's own number; this file never calculates. A missing value is a word, not a zero.

const SIZE = { hero: 'text-metric', lead: 'text-h2', base: 'text-xl' };

/** `missing` is the sentence to show instead of a figure ("Not calculated", "No record"). */
export function MetricValue({ label, value, unit, missing, size = 'base', note, as: Tag = 'div', className = '', ...rest }) {
  const absent = value === null || value === undefined;
  return (
    <Tag className={`min-w-0 ${className}`} {...rest}>
      {label && <p className="text-ui text-fg-secondary">{label}</p>}
      <p className={`font-display font-bold tabular-nums text-fg-primary ${absent ? 'text-h3 text-fg-secondary' : SIZE[size]}`}>
        {absent ? missing : value}
        {!absent && unit && ' ' /* also between the two when they are read aloud or copied */}
        {!absent && unit && <span className="ml-0.5 whitespace-nowrap font-sans text-ui font-medium tracking-normal text-fg-secondary">{unit}</span>}
      </p>
      {note && <div className="mt-1 text-ui text-fg-secondary">{note}</div>}
    </Tag>
  );
}

/** The same figure for another period, side by side. It states no change: only an approved base year allows that. */
export function MetricTrend({ label, value, unit, missing, note }) {
  const absent = value === null || value === undefined;
  return (
    <p className="text-ui text-fg-secondary" data-metric-trend>
      {label}: <span className="font-semibold tabular-nums text-fg-primary">{absent ? missing : `${value} ${unit || ''}`.trim()}</span>
      {note && <span className="block text-caption text-fg-muted">{note}</span>}
    </p>
  );
}
