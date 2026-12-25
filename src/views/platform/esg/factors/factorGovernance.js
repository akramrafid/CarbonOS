// Emission-factor governance rules for display. Approval itself is enforced by the API (dual control: the author of
// a factor can never approve it); these helpers only describe each factor's state honestly.

const BD_REGION = /^BD(\b|-|_)/i;

/** Factor rows that are a Bangladesh grid-average electricity factor. */
export function isBangladeshGridFactor(factor) {
  return factor?.activity_type === 'electricity' && factor?.factor_kind === 'grid_average' && BD_REGION.test(String(factor?.region || ''));
}

/**
 * State of the Bangladesh grid-average factor across organisation and platform factors.
 * - approved           an approved published factor with document, page and file fingerprint exists → the newest one
 * - evidence-missing   approved, but without that evidence: a report that uses it cannot be locked
 * - awaiting-approval  only drafts exist; `syntheticOnly` when every draft comes from unverified derived inputs
 * - missing            no factor at all
 * A SYNTHETIC factor is never reported as approved, whatever its status field says.
 */
export function bangladeshGridStatus(factors = []) {
  const grid = (Array.isArray(factors) ? factors : []).filter(isBangladeshGridFactor);
  const approved = grid
    .filter((f) => f.status === 'APPROVED' && f.provenance_class !== 'SYNTHETIC')
    .sort((a, b) => String(b.valid_from || '').localeCompare(String(a.valid_from || '')));
  const evidenced = approved.find((f) => f.source_file_sha256 && f.source_page_number && f.source_url);
  if (evidenced) return { state: 'approved', factor: evidenced };
  if (approved.length) return { state: 'evidence-missing', factor: approved[0] }; // the service blocks the report
  const drafts = grid.filter((f) => f.status === 'DRAFT' || f.provenance_class === 'SYNTHETIC');
  if (drafts.length) {
    return { state: 'awaiting-approval', count: drafts.length, syntheticOnly: drafts.every((f) => f.provenance_class === 'SYNTHETIC') };
  }
  return { state: 'missing' };
}

/**
 * What the signed-in user can do with a factor.
 * 'approve' only for an admin who did not create the draft; 'own-draft' tells the author a second person is needed.
 */
export function approvalAction(factor, { canAdmin, me }) {
  if (factor?.status !== 'DRAFT') return 'none';
  if (factor.provenance_class === 'SYNTHETIC') return 'blocked-synthetic';
  if (!canAdmin || factor.is_global) return 'awaiting'; // a platform factor is decided by the platform's operators
  return factor.created_by === me ? 'own-draft' : 'approve';
}

/** Retiring needs two people as well: 'request', then 'decide' by another administrator. */
export function retirementAction(factor, { canAdmin, me }) {
  if (!canAdmin || factor?.is_global || !['APPROVED', 'SUPERSEDED'].includes(factor?.status)) return 'none';
  if (!factor.retire_requested_by) return 'request';
  return factor.retire_requested_by === me ? 'own-request' : 'decide';
}

/** The family without the prefix that keeps organisations apart. */
export const familyName = (factor) => factor.family.split(':').slice(1).join(':') || factor.family;

/** Effective period as text; an open-ended factor has no end date. */
export function effectivePeriod(factor) {
  if (!factor?.valid_from) return '—';
  return `${factor.valid_from} → ${factor.valid_to || 'open'}`;
}

/** Filter the register by approval state and activity. */
export function filterFactors(factors = [], { status = '', activity = '' } = {}) {
  return (Array.isArray(factors) ? factors : []).filter((f) => (!status || f.status === status) && (!activity || f.activity_type === activity));
}
