// The five steps between data and a compliance outcome, kept distinct. CarbonOS can show the first three from its own
// records; independent verification and regulatory compliance happen outside it and are never inferred.

/**
 * @param {{ period?: { status?: string } | null, report?: { requirements?: Array<{ missing?: string[] }>, all_requirements_addressed?: boolean } | null, snapshotCount?: number | null }} input
 */
export function assuranceLadder({ period = null, report = null, snapshotCount = null } = {}) {
  const requirements = Array.isArray(report?.requirements) ? report.requirements : [];
  const withEvidence = requirements.filter((q) => !(q.missing || []).length).length;
  const locked = period?.status === 'LOCKED';
  const addressed = Boolean(report?.all_requirements_addressed);

  return [
    {
      id: 'prepared',
      state: snapshotCount == null ? 'unknown' : snapshotCount > 0 ? 'done' : 'todo',
      count: snapshotCount,
    },
    {
      id: 'evidence',
      state: !report ? 'unknown' : requirements.length > 0 && withEvidence === requirements.length ? 'done' : 'todo',
      detail: report ? { withEvidence, total: requirements.length } : null,
    },
    {
      id: 'internalReview',
      state: !period ? 'unknown' : locked && addressed ? 'done' : 'todo',
      detail: { locked, addressed },
    },
    // Never derived from CarbonOS data: an assurance provider's opinion and a regulator's decision are external.
    { id: 'independentVerification', state: 'outside' },
    { id: 'regulatoryCompliance', state: 'outside' },
  ];
}
