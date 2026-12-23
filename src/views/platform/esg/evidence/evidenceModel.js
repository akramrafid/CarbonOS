// Evidence Vault display rules. Model confidence and human verification are different facts and are kept apart:
// a value is "verified" only when a person confirmed, corrected or entered it, whatever the model's confidence.

const HUMAN_STATES = new Set(['confirmed', 'corrected', 'entered']);
export const LETTER_PAGE = { width: 612, height: 792 }; // PDF points; the extractor stores boxes in this space

/** Review state of one extracted value: awaiting, verified (by a person) or rejected. */
export function valueReviewState(value) {
  const status = String(value?.status || '').toLowerCase();
  if (HUMAN_STATES.has(status)) return { state: 'verified', status };
  if (status === 'rejected') return { state: 'rejected', status };
  return { state: 'awaiting', status: status || 'extracted' };
}

/**
 * The model's own confidence as a whole percentage, or null when there is none (rule matches and manual entries have
 * no model confidence). Never presented as verification.
 */
export function modelConfidence(value) {
  const c = Number(value?.confidence);
  if (value?.confidence === null || value?.confidence === undefined || !Number.isFinite(c)) return null;
  return Math.round(Math.max(0, Math.min(1, c)) * 100);
}

/** Counts by review state, plus values the extractor found but could not map to a parameter. */
export function summarizeValues(values = []) {
  const list = Array.isArray(values) ? values : [];
  const summary = { total: list.length, awaiting: 0, verified: 0, rejected: 0, unmapped: 0 };
  list.forEach((v) => {
    summary[valueReviewState(v).state] += 1;
    if (!v.parameter_key) summary.unmapped += 1;
  });
  return summary;
}

/** Pages that carry at least one source box, ascending. */
export function pagesWithBoxes(values = []) {
  return [...new Set((Array.isArray(values) ? values : [])
    .filter((v) => Array.isArray(v.bbox) && v.bbox.length === 4)
    .map((v) => Number(v.page) || 1))].sort((a, b) => a - b);
}

/**
 * Source regions on one page, in the extractor's coordinate space. The view box grows to fit any box beyond the
 * Letter page (e.g. A4) so nothing is clipped; coordinates are never rescaled.
 */
export function regionsForPage(values = [], page = 1) {
  const regions = (Array.isArray(values) ? values : [])
    .filter((v) => Array.isArray(v.bbox) && v.bbox.length === 4 && (Number(v.page) || 1) === page)
    .map((v) => ({ id: v.id, bbox: v.bbox.map(Number), state: valueReviewState(v).state, unmapped: !v.parameter_key }));
  const width = Math.max(LETTER_PAGE.width, ...regions.map((r) => r.bbox[2]));
  const height = Math.max(LETTER_PAGE.height, ...regions.map((r) => r.bbox[3]));
  return { regions, width, height };
}

/** Ledger records created when this bill was posted (their source reference names the bill). */
export function linkedActivityRecords(activities = [], billId) {
  const prefix = `bill ${billId} `;
  return (Array.isArray(activities) ? activities : []).filter((a) => String(a.source_ref || '').startsWith(prefix));
}

/** Whole-percentage OCR confidence for a suggestion proposal, or null when unmeasured (rule matches). */
export function formatSuggestionConfidence(confidence) {
  const c = Number(confidence);
  if (confidence === null || confidence === undefined || !Number.isFinite(c)) return null;
  return Math.round(Math.max(0, Math.min(1, c)) * 100);
}

/** Whether a suggestion may prefill the human manual-entry form (never auto-verifies or overwrites live rows). */
export function isManualEntryEligible(proposal, { canWrite, billStatus, liveKeys } = {}) {
  if (!canWrite || billStatus === 'POSTED' || !proposal) return false;
  if (proposal.state !== 'extracted' || !proposal.value || !proposal.parameter_key) return false;
  if (proposal.human_verification_status && proposal.human_verification_status !== 'unverified') return false;
  return !(liveKeys && liveKeys.has(proposal.parameter_key));
}

/** The name the person gave the file. The server stores it behind the file's SHA-256. */
export const documentName = (bill) => String(bill?.filename || bill?.id || '').replace(/^[0-9a-f]{64}_/, '');

/** The bill a ledger record was read from, or null when it did not come from one. */
export const billIdOf = (record) => String(record?.source_ref || '').match(/^bill ([0-9a-f-]{36}) /)?.[1] || null;

export const BILL_TYPES = ['electricity_bill', 'gas_bill', 'fuel_record', 'refrigerant_record'];
export const DOCUMENT_TYPES = [...BILL_TYPES, 'renewable_record', 'meter_reading', 'supplier_declaration', 'factor_source', 'environmental_compliance', 'other'];
export const DOCUMENT_STATUSES = ['DRAFT', 'UPLOADED', 'PROCESSING', 'NEEDS_REVIEW', 'APPROVED', 'REJECTED', 'SUPERSEDED', 'ARCHIVED'];

export const isBeingRead = (doc) => ['UPLOADED', 'PROCESSING'].includes(doc?.status);

/** The way of one document, from the service's own status and blockers: upload, read, check values (bills), decide. */
export function documentSteps(doc, blockers = []) {
  const { status } = doc;
  const guided = doc.origin !== 'upload';
  const unread = (doc.findings || []).some((f) => f.blocking);
  const waits = blockers.includes('VALUES_NOT_CHECKED') || blockers.includes('BLOCKING_FINDINGS');
  const read = status === 'UPLOADED' ? ['todo', 'queued'] : status === 'PROCESSING' ? ['current', 'reading'] : status === 'DRAFT' || !doc.sha256 ? ['todo'] : unread ? ['blocked', 'unread'] : ['done'];
  const past = !['DRAFT', 'UPLOADED', 'PROCESSING'].includes(status);
  const check = !past ? ['todo'] : status === 'NEEDS_REVIEW' ? (waits ? ['current', 'checkOpen'] : ['done']) : ['done'];
  const decided = {
    NEEDS_REVIEW: waits ? ['todo'] : ['current', guided ? 'decideGuided' : 'decide'], APPROVED: ['done', 'approved'], REJECTED: ['blocked', 'rejected'],
    SUPERSEDED: ['done', 'superseded'], ARCHIVED: ['unknown', 'archived'],
  }[status] || ['todo'];
  return [['upload', status === 'DRAFT' ? ['current'] : ['done']], ['read', read], ...(BILL_TYPES.includes(doc.document_type) ? [['check', check]] : []), ['decide', decided]]
    .map(([id, [state, detail]]) => ({ id, state, detail }));
}
