'use client';

// Counts of records by state (approved, waiting, draft, rejected). Counts only: it is not a score.
import { ChartFrame } from './ChartFrame';
import { StatusChip } from '../StatusChip';

const FILL = { success: 'bg-status-success', waiting: 'bg-status-warning', danger: 'bg-status-danger', neutral: 'bg-border-strong' };

/** segments: [{ id, label, count: number | null, tone, href? }] */
export function ProgressSegments({ title, unit, source, segments, none, renderLabel = (s) => s.label, ...rest }) {
  return (
    <ChartFrame title={title} unit={unit} source={source} {...rest}>
      <div aria-hidden="true" className="flex h-2.5 gap-0.5 overflow-hidden rounded-sm bg-bg-muted">
        {segments.map((s) => (s.count > 0 ? <span key={s.id} className={FILL[s.tone]} style={{ flexGrow: s.count }} /> : null))}
      </div>
      <ul className="grid grid-cols-[repeat(auto-fit,minmax(11rem,1fr))] gap-x-6 gap-y-1">
        {segments.map((s) => (
          <li key={s.id} data-segment={s.id} className="flex items-center justify-between gap-2 border-b border-border-subtle py-1.5">
            <StatusChip tone={s.tone}>{renderLabel(s)}</StatusChip>
            <span className="text-ui font-semibold tabular-nums text-fg-primary">{s.count ?? <span className="font-normal text-fg-secondary">{none}</span>}</span>
          </li>
        ))}
      </ul>
    </ChartFrame>
  );
}
