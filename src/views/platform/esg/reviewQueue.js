// Counts of records waiting for a reviewer, for the shell's review queue.
// Activities and factors filter by status on the server, so their totals are exact. Scope 3 records and metrics have
// no status filter, so they are counted from one page and reported as unknown (null) when the page is incomplete —
// an undercount would read as a real number.

const PAGE = 200;

/**
 * @param {{ total?: number, items?: Array<{ status?: string }> } | null | undefined} page
 * @returns {number | null}
 */
export function countSubmitted(page) {
  const items = Array.isArray(page?.items) ? page.items : null;
  if (!items || (typeof page.total === 'number' && page.total > items.length)) return null;
  return items.filter((item) => item.status === 'SUBMITTED').length;
}

/** @param {{ total?: number } | null | undefined} page */
function exactTotal(page) {
  return typeof page?.total === 'number' ? page.total : null;
}

/**
 * Load review-queue counts for the active organisation. Any request that fails yields null for that count.
 * @param {(path: string) => Promise<any>} get  esgGet
 */
export async function loadReviewQueue(get) {
  const safe = (path) => get(path).catch(() => null);
  const [activities, factors, scope3, metrics] = await Promise.all([
    safe('/api/esg/activities?status=SUBMITTED&limit=1'),
    safe('/api/esg/factors?status=DRAFT&limit=1'),
    safe(`/api/esg/scope3-records?limit=${PAGE}`),
    safe(`/api/esg/metrics?limit=${PAGE}`),
  ]);
  return {
    activities: exactTotal(activities),
    factors: exactTotal(factors),
    scope3: countSubmitted(scope3),
    metrics: countSubmitted(metrics),
  };
}

/** Sum of the known counts; unknown counts are left out rather than guessed. */
export function reviewQueueTotal(queue) {
  if (!queue) return 0;
  return ['activities', 'factors', 'scope3', 'metrics'].reduce((sum, key) => sum + (queue[key] ?? 0), 0);
}
