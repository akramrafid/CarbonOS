/**
 * CarbonOS Universal 5-Dimension Provenance Contract.
 *
 * Models five independent, orthogonal provenance dimensions so live status,
 * verification status, connectivity, freshness, and lineage are never conflated.
 */

export const PROVENANCE_ORIGINS = Object.freeze({
  LIVE_OBSERVED: 'live_observed',
  MODELED: 'modeled',
  SYNTHETIC: 'synthetic',
  DEMO_FIXTURE: 'demo_fixture',
  CACHED_SNAPSHOT: 'cached_snapshot',
  UNAVAILABLE: 'unavailable',
});

export const VERIFICATION_STATES = Object.freeze({
  EXTERNALLY_VERIFIED: 'externally_verified',
  INTERNALLY_REVIEWED: 'internally_reviewed',
  DRAFT_UNVERIFIED: 'draft_unverified',
  NOT_VERIFIABLE: 'not_verifiable',
});

export const CONNECTIVITY_STATES = Object.freeze({
  CONNECTED: 'connected',
  DEGRADED: 'degraded',
  OFFLINE: 'offline',
  UNCONFIGURED: 'unconfigured',
});

export const FRESHNESS_STATES = Object.freeze({
  FRESH: 'fresh',
  STALE: 'stale',
  UNKNOWN: 'unknown',
});

/** @type {Set<string>} */
const VALID_ORIGINS = new Set(Object.values(PROVENANCE_ORIGINS));
/** @type {Set<string>} */
const VALID_VERIFICATION = new Set(Object.values(VERIFICATION_STATES));
/** @type {Set<string>} */
const VALID_CONNECTIVITY = new Set(Object.values(CONNECTIVITY_STATES));

/**
 * Compute freshness state from an ISO timestamp and max age threshold.
 * @param {string | null | undefined} observedAt
 * @param {number | null | undefined} maxAgeMs
 * @param {number} [nowMs]
 */
export function evaluateFreshness(observedAt, maxAgeMs = 15 * 60 * 1000, nowMs = Date.now()) {
  if (!observedAt) {
    return {
      observedAt: null,
      maxAgeMs: maxAgeMs ?? null,
      status: FRESHNESS_STATES.UNKNOWN,
    };
  }
  const parsed = Date.parse(observedAt);
  if (Number.isNaN(parsed)) {
    return {
      observedAt: null,
      maxAgeMs: maxAgeMs ?? null,
      status: FRESHNESS_STATES.UNKNOWN,
    };
  }
  const ageMs = Math.max(0, nowMs - parsed);
  const status =
    typeof maxAgeMs === 'number' && maxAgeMs > 0 && ageMs > maxAgeMs
      ? FRESHNESS_STATES.STALE
      : FRESHNESS_STATES.FRESH;

  return {
    observedAt: new Date(parsed).toISOString(),
    maxAgeMs: maxAgeMs ?? null,
    status,
  };
}

/**
 * Create a normalized, invariant-checked 5-dimension provenance contract.
 * Prevents synthetic/demo/unavailable data from ever claiming external verification
 * or live connectivity.
 *
 * @param {object} input
 * @param {string} [input.origin]
 * @param {string} [input.verification]
 * @param {string} [input.connectivity]
 * @param {string | null} [input.observedAt]
 * @param {number | null} [input.maxAgeMs]
 * @param {number} [input.nowMs]
 * @param {object} [input.lineage]
 */
export function createProvenanceContract(input = {}) {
  const origin = VALID_ORIGINS.has(input.origin) ? input.origin : PROVENANCE_ORIGINS.UNAVAILABLE;
  let verification = VALID_VERIFICATION.has(input.verification)
    ? input.verification
    : VERIFICATION_STATES.DRAFT_UNVERIFIED;
  let connectivity = VALID_CONNECTIVITY.has(input.connectivity)
    ? input.connectivity
    : CONNECTIVITY_STATES.UNCONFIGURED;

  const lineage = {
    sourceSystem: input.lineage?.sourceSystem || 'unspecified',
    methodology: input.lineage?.methodology || null,
    factorVersion: input.lineage?.factorVersion || null,
    evidenceRef: input.lineage?.evidenceRef || null,
  };

  // Invariant 1: Synthetic, demo, or unavailable records cannot be externally verified.
  if (
    origin === PROVENANCE_ORIGINS.SYNTHETIC ||
    origin === PROVENANCE_ORIGINS.DEMO_FIXTURE ||
    origin === PROVENANCE_ORIGINS.UNAVAILABLE
  ) {
    verification = VERIFICATION_STATES.NOT_VERIFIABLE;
  }

  // Invariant 2: External verification requires a concrete evidence reference.
  if (verification === VERIFICATION_STATES.EXTERNALLY_VERIFIED && !lineage.evidenceRef) {
    verification = VERIFICATION_STATES.DRAFT_UNVERIFIED;
  }

  // Invariant 3: Unavailable origin cannot report connected state.
  if (origin === PROVENANCE_ORIGINS.UNAVAILABLE && connectivity === CONNECTIVITY_STATES.CONNECTED) {
    connectivity = CONNECTIVITY_STATES.OFFLINE;
  }

  const freshness = evaluateFreshness(input.observedAt, input.maxAgeMs, input.nowMs);

  return Object.freeze({
    origin,
    verification,
    connectivity,
    freshness: Object.freeze(freshness),
    lineage: Object.freeze(lineage),
  });
}

/**
 * Live badges may ONLY render when data is live_observed, connected, and fresh.
 * Never returns true for synthetic, demo, modeled, cached, stale, or offline data.
 * @param {ReturnType<typeof createProvenanceContract> | null | undefined} contract
 */
export function canDisplayLiveBadge(contract) {
  if (!contract) return false;
  return (
    contract.origin === PROVENANCE_ORIGINS.LIVE_OBSERVED &&
    contract.connectivity === CONNECTIVITY_STATES.CONNECTED &&
    contract.freshness?.status === FRESHNESS_STATES.FRESH
  );
}

/**
 * External verification badges may ONLY render when externally_verified on
 * non-synthetic/non-demo data with a concrete evidence reference.
 * @param {ReturnType<typeof createProvenanceContract> | null | undefined} contract
 */
export function canDisplayVerifiedBadge(contract) {
  if (!contract) return false;
  if (
    contract.origin === PROVENANCE_ORIGINS.SYNTHETIC ||
    contract.origin === PROVENANCE_ORIGINS.DEMO_FIXTURE ||
    contract.origin === PROVENANCE_ORIGINS.UNAVAILABLE
  ) {
    return false;
  }
  return (
    contract.verification === VERIFICATION_STATES.EXTERNALLY_VERIFIED &&
    Boolean(contract.lineage?.evidenceRef)
  );
}

/**
 * Resolve deterministic display metadata for UI badges and banners.
 * @param {ReturnType<typeof createProvenanceContract>} contract
 */
export function resolveProvenanceDisplay(contract) {
  const normalized =
    contract && contract.freshness && typeof contract.freshness.status === 'string'
      ? contract
      : createProvenanceContract(contract || {});

  if (canDisplayLiveBadge(normalized)) {
    const verified = canDisplayVerifiedBadge(normalized);
    return {
      code: 'LIVE_OBSERVED',
      variant: 'emerald',
      dot: true,
      label: verified ? 'LIVE · VERIFIED' : 'LIVE · UNVERIFIED',
      bannerLabel: verified
        ? 'LIVE OBSERVED DATA — EXTERNALLY VERIFIED'
        : 'LIVE OBSERVED TELEMETRY — PENDING EXTERNAL VERIFICATION',
      assuranceBadge: verified ? 'Externally Verified' : 'Pending Verification',
    };
  }

  if (normalized.origin === PROVENANCE_ORIGINS.DEMO_FIXTURE) {
    return {
      code: 'DEMO_FIXTURE',
      variant: 'info',
      dot: false,
      label: 'DEMO SAMPLE',
      bannerLabel: 'DEMO FIXTURE — SAMPLE DATA (NOT LIVE OR AUDITED)',
      assuranceBadge: 'Demo Only — Not Audited',
    };
  }

  if (normalized.origin === PROVENANCE_ORIGINS.SYNTHETIC) {
    return {
      code: 'SYNTHETIC',
      variant: 'warning',
      dot: false,
      label: 'SYNTHETIC',
      bannerLabel: 'SYNTHETIC DATA — ILLUSTRATIVE ONLY (NOT FIELD-MEASURED)',
      assuranceBadge: 'Not Assurance-Grade',
    };
  }

  if (normalized.origin === PROVENANCE_ORIGINS.CACHED_SNAPSHOT || normalized.freshness.status === FRESHNESS_STATES.STALE) {
    return {
      code: 'STALE_CACHED',
      variant: 'warning',
      dot: false,
      label: 'STALE SNAPSHOT',
      bannerLabel: 'STALE OR CACHED SNAPSHOT — REFRESH REQUIRED',
      assuranceBadge: 'Stale Snapshot',
    };
  }

  if (normalized.origin === PROVENANCE_ORIGINS.MODELED) {
    return {
      code: 'MODELED',
      variant: 'neutral',
      dot: false,
      label:
        normalized.verification === VERIFICATION_STATES.INTERNALLY_REVIEWED
          ? 'MODELED · REVIEWED'
          : 'MODELED · DRAFT',
      bannerLabel: 'MODELED ESTIMATE — NOT EXTERNALLY ASSURED',
      assuranceBadge: 'Model Estimate Only',
    };
  }

  return {
    code: 'UNAVAILABLE',
    variant: 'neutral',
    dot: false,
    label: normalized.connectivity === CONNECTIVITY_STATES.OFFLINE ? 'OFFLINE' : 'UNAVAILABLE',
    bannerLabel: 'BACKEND OR DATA SOURCE UNAVAILABLE',
    assuranceBadge: 'Unavailable',
  };
}

export const DEMO_PROVENANCE_CONTRACT = createProvenanceContract({
  origin: PROVENANCE_ORIGINS.DEMO_FIXTURE,
  verification: VERIFICATION_STATES.NOT_VERIFIABLE,
  connectivity: CONNECTIVITY_STATES.UNCONFIGURED,
  lineage: {
    sourceSystem: 'carbonos-demo-sandbox',
    methodology: 'Illustrative sandbox fixtures',
  },
});

export const SYNTHETIC_PROVENANCE_CONTRACT = createProvenanceContract({
  origin: PROVENANCE_ORIGINS.SYNTHETIC,
  verification: VERIFICATION_STATES.NOT_VERIFIABLE,
  connectivity: CONNECTIVITY_STATES.UNCONFIGURED,
  lineage: {
    sourceSystem: 'carbonos-synthetic-model',
    methodology: 'Illustrative synthetic estimation',
  },
});
