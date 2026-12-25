// Search and sort for one loaded page of ledger records (the API filters and paginates; it has no free-text search).
// Quantities are only compared within the same unit: ranking kWh against litres would be meaningless.

const STATUS_ORDER = { REJECTED: 0, SUBMITTED: 1, DRAFT: 2, APPROVED: 3, SUPERSEDED: 4 };

const text = (value) => String(value ?? '').toLowerCase();

/**
 * @param {Array<object>} rows
 * @param {{ query?: string, sort?: 'date' | 'date-desc' | 'quantity-desc' | 'status', facilityName?: Record<string, string>, activityName?: (type: string) => string }} options
 */
export function filterAndSortPage(rows = [], { query = '', sort = 'date', facilityName = {}, activityName = (type) => type } = {}) {
  const q = query.trim().toLowerCase();
  const matches = (r) => !q || [r.activity_type, activityName(r.activity_type), r.meter_ref, r.source_ref, r.evidence_snippet, facilityName[r.facility_id], r.status]
    .some((field) => text(field).includes(q));
  const list = (Array.isArray(rows) ? rows : []).filter(matches);

  const byDate = (a, b) => String(a.activity_start || '').localeCompare(String(b.activity_start || ''));
  const comparators = {
    date: byDate,
    'date-desc': (a, b) => byDate(b, a),
    'quantity-desc': (a, b) => String(a.unit || '').localeCompare(String(b.unit || '')) || Number(b.quantity) - Number(a.quantity),
    status: (a, b) => (STATUS_ORDER[a.status] ?? 9) - (STATUS_ORDER[b.status] ?? 9) || byDate(a, b),
  };
  return [...list].sort(comparators[sort] || byDate);
}
