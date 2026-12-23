// The way from records to a locked report, as six steps. The states come from what the service reports; a step is never
// ticked here, and only the service decides whether a period can be locked.

/**
 * counts: { DRAFT, SUBMITTED, REJECTED } or null while unknown; coverage: the period's coverage answer or null;
 * run: the latest calculation, null when there is none, undefined while unknown; snapshots: locked reports or null.
 */
export function periodSteps({ period, counts, coverage, run, snapshots }) {
  const locked = period?.status === 'LOCKED';
  const known = (value, state) => (value === null || value === undefined ? 'unknown' : state);
  const unfinished = counts ? counts.DRAFT + counts.REJECTED : null;
  const gaps = coverage ? (coverage.series || []).reduce((n, s) => n + s.months.filter((m) => !['approved', 'not_due'].includes(m.status)).length, 0) : null;
  const blocking = run ? (run.exceptions || []).filter((x) => x.blocking).length : null;
  const outdated = Boolean(run && period && run.period_revision !== period.revision);
  const steps = [
    { id: 'review', count: unfinished, state: known(unfinished, unfinished > 0 ? 'todo' : 'done') },
    // Months without an approved record do not stop a lock: the report names them. So they are open points, not a barrier.
    { id: 'evidence', count: gaps, state: known(gaps, gaps > 0 ? 'attention' : 'done') },
    { id: 'approvals', count: counts?.SUBMITTED ?? null, state: known(counts, counts?.SUBMITTED > 0 ? 'todo' : 'done') },
    { id: 'validate', count: blocking, state: locked ? 'done' : run === undefined ? 'unknown' : !run || outdated ? 'todo' : blocking > 0 ? 'blocked' : 'done', reason: locked ? 'locked' : !run ? 'none' : outdated ? 'outdated' : blocking > 0 ? 'blocking' : 'clear' },
    { id: 'lock', state: locked ? 'done' : 'todo' },
    { id: 'report', count: snapshots?.length ?? null, state: known(snapshots, snapshots?.length > 0 ? 'done' : 'todo') },
  ];
  // The next step is named only when everything before it is known and free.
  const next = steps.find((s) => ['todo', 'blocked', 'unknown'].includes(s.state));
  if (next?.state === 'todo' && !locked) next.state = 'current';
  return steps;
}
