// Pure aggregation and normalization helpers for the ESG Workspace Overview dashboard.
// Normalizes the ledger API's shapes
// without fabricating numbers when records or calculations are absent.

export function toFiniteNumber(value) {
  if (value === null || value === undefined || value === '') return null;
  const num = Number(value);
  return Number.isFinite(num) ? num : null;
}

export function formatTonnes(tonnes, maximumFractionDigits = 3) {
  const num = toFiniteNumber(tonnes);
  if (num === null) return null;
  return num.toLocaleString(undefined, { maximumFractionDigits });
}

export function normalizeStatus(status) {
  if (!status) return 'UNKNOWN';
  return String(status).trim().toUpperCase();
}

function kgToTonnes(kgValue, fallbackTonnes = null) {
  const kg = toFiniteNumber(kgValue);
  if (kg !== null) return kg / 1000;
  return toFiniteNumber(fallbackTonnes);
}

/**
 * GHG inventory totals of a calculation run. The service adds them up; the browser converts kg to tonnes.
 * A run made before methodology 1.5 has no Scope 3 and no overall total: both stay null until it is calculated again.
 */
export function extractRunScopeTotals(run) {
  if (!run) {
    return {
      hasRun: false, runId: null, scope1Tonnes: null, scope2LocationTonnes: null, scope2MarketTonnes: null, scope3Tonnes: null,
      totalTonnes: null, uncertainty: null, boundaryMethod: null, methodologyVersion: null, gwpBasis: null, inputSha256: null,
      createdBy: null, createdAt: null, periodRevision: null, blockingExceptions: [], warningExceptions: [], memo: {}, excluded: [],
    };
  }

  const scope1Tonnes = kgToTonnes(run.scope1_kg, run.summary?.scope1_tco2e);
  const scope2LocationTonnes = kgToTonnes(run.scope2_location_kg, run.summary?.scope2_tco2e);
  const scope2MarketTonnes = kgToTonnes(run.scope2_market_kg, run.summary?.scope2_market_tco2e);

  const exceptions = Array.isArray(run.exceptions) ? run.exceptions : [];
  return {
    hasRun: true,
    runId: run.id || null,
    scope1Tonnes,
    scope2LocationTonnes,
    scope2MarketTonnes,
    scope3Tonnes: kgToTonnes(run.scope3?.total_kg),
    totalTonnes: kgToTonnes(run.total_location_based_kg),
    uncertainty: run.uncertainty ? { ...run.uncertainty, scope3: run.scope3?.uncertainty || null, total: run.combined_uncertainty || null } : null,
    boundaryMethod: run.boundary_method || null,
    methodologyVersion: run.methodology_version || null,
    gwpBasis: run.gwp_basis || null,
    inputSha256: run.input_sha256 || null,
    createdBy: run.created_by || null,
    createdAt: run.created_at || null,
    periodRevision: run.period_revision ?? null,
    blockingExceptions: exceptions.filter((x) => Boolean(x.blocking)),
    warningExceptions: exceptions.filter((x) => !x.blocking),
    memo: run.memo && typeof run.memo === 'object' ? run.memo : {},
    excluded: Array.isArray(run.excluded) ? run.excluded : [],
  };
}

/**
 * Normalize disclosure coverage metrics without claiming regulatory compliance.
 */
export function summarizeDisclosureCoverage(report) {
  if (!report) return null;

  if (report.counts && Array.isArray(report.requirements)) {
    const total = report.requirements.length;
    const counts = report.counts || {};
    const addressed = (counts.PUBLISHED || 0) + (counts.APPROVED || 0) + (counts.NOT_APPLICABLE || 0);
    const gaps = Math.max(0, total - addressed);
    return {
      framework: report.framework || 'GRI',
      templateVersion: report.template_version || null,
      materialityPerspective: report.materiality_perspective || null,
      addressed,
      total,
      gaps,
      pctAddressed: total > 0 ? Math.round((addressed / total) * 100) : 0,
      allAddressed: Boolean(report.all_requirements_addressed),
      requirementsPreview: report.requirements.slice(0, 6).map((q) => ({
        ref: q.ref,
        title: q.title,
        status: normalizeStatus(q.status),
        missingCount: Array.isArray(q.missing) ? q.missing.length : 0,
      })),
    };
  }

  if (Array.isArray(report.sections)) {
    const total = report.sections.length;
    return {
      framework: report.framework || 'Framework',
      templateVersion: null,
      materialityPerspective: null,
      addressed: 0,
      total,
      gaps: total,
      pctAddressed: 0,
      allAddressed: false,
      requirementsPreview: report.sections.slice(0, 6).map((s) => ({
        ref: s.code,
        title: s.name,
        status: 'DRAFT',
        missingCount: s.total_tco2e || s.metric ? 0 : 1,
      })),
    };
  }

  return null;
}

