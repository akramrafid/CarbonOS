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
 * Extract deterministic GHG inventory totals from a CalculationRun and approved Scope 3 records.
 * Returns null values (never placeholders) when no calculation run or approved Scope 3 data exists.
 */
export function extractRunScopeTotals(run, scope3Records = []) {
  const listScope3 = Array.isArray(scope3Records) ? scope3Records : [];
  const approvedScope3 = listScope3.filter((r) => normalizeStatus(r.status) === 'APPROVED');

  let scope3Tonnes = null;
  if (approvedScope3.length > 0) {
    scope3Tonnes = approvedScope3.reduce((sum, r) => {
      const t = kgToTonnes(r.emissions_kg, r.co2e_tonnes);
      return sum + (t || 0);
    }, 0);
  }

  if (!run) {
    return {
      hasRun: false,
      runId: null,
      scope1Tonnes: null,
      scope2LocationTonnes: null,
      scope2MarketTonnes: null,
      scope3Tonnes,
      scope3ApprovedCount: approvedScope3.length,
      scope3TotalCount: listScope3.length,
      totalTonnes: scope3Tonnes,
      uncertainty: null,
      boundaryMethod: null,
      methodologyVersion: null,
      gwpBasis: null,
      inputSha256: null,
      createdBy: null,
      createdAt: null,
      periodRevision: null,
      blockingExceptions: [],
      warningExceptions: [],
      memo: {},
      excluded: [],
    };
  }

  const scope1Tonnes = kgToTonnes(run.scope1_kg, run.summary?.scope1_tco2e);
  const scope2LocationTonnes = kgToTonnes(run.scope2_location_kg, run.summary?.scope2_tco2e);
  const scope2MarketTonnes = run.scope2_market_kg != null
    ? kgToTonnes(run.scope2_market_kg)
    : toFiniteNumber(run.summary?.scope2_market_tco2e);

  if (scope3Tonnes === null && run.summary?.scope3_tco2e != null && listScope3.length === 0) {
    scope3Tonnes = toFiniteNumber(run.summary.scope3_tco2e);
  }

  const parts = [scope1Tonnes, scope2LocationTonnes, scope3Tonnes].filter((v) => v !== null);
  const totalTonnes = parts.length > 0 ? parts.reduce((a, b) => a + b, 0) : null;

  const exceptions = Array.isArray(run.exceptions) ? run.exceptions : [];
  return {
    hasRun: true,
    runId: run.id || null,
    scope1Tonnes,
    scope2LocationTonnes,
    scope2MarketTonnes,
    scope3Tonnes,
    scope3ApprovedCount: approvedScope3.length,
    scope3TotalCount: listScope3.length,
    totalTonnes,
    uncertainty: run.uncertainty || null,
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

