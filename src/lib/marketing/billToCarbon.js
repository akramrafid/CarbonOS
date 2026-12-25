/**
 * Homepage bill-to-carbon demonstration data and arithmetic.
 *
 * The activity and factor are fictional. The line is computed the way inference/esg_rag/accounting.py computes it: exact decimal multiplication, kg quantised to
 * 6 places and tonnes to 3 places with ROUND_HALF_UP, and the engine's formula string.
 * tests/test_esg_marketing_bill_demo.py runs the real engine on the same inputs (tests/fixtures/marketing_bill_demo.json).
 *
 * Nothing here is sent anywhere or written to a ledger: it is a client-side explanation.
 */
import {
  createProvenanceContract,
  PROVENANCE_ORIGINS,
  CONNECTIVITY_STATES,
} from '../provenance.js';

const DECIMAL_PATTERN = /^-?\d+(\.\d+)?$/;
const KG_PLACES = 6; // accounting.KG_PRECISION
const TONNE_PLACES = 3; // accounting.TONNE_PRECISION
export const METHODOLOGY_VERSION = 'carbonos-ghg-scope12-1.4'; // accounting.METHODOLOGY_VERSION

function parseDecimal(value) {
  const text = String(value).trim();
  if (!DECIMAL_PATTERN.test(text)) {
    throw new Error(`Not a decimal number: "${value}"`);
  }
  const negative = text.startsWith('-');
  const [whole, fraction = ''] = text.replace('-', '').split('.');
  return { digits: BigInt(`${whole}${fraction}`) * (negative ? -1n : 1n), scale: fraction.length };
}

function formatDecimal(digits, scale) {
  const negative = digits < 0n;
  const raw = (negative ? -digits : digits).toString().padStart(scale + 1, '0');
  const body = scale === 0 ? raw : `${raw.slice(0, raw.length - scale)}.${raw.slice(raw.length - scale)}`;
  return negative ? `-${body}` : body;
}

/** Exact product of two decimal strings; the scale is the sum of both scales, like Python's Decimal. */
export function multiplyDecimals(a, b) {
  const x = parseDecimal(a);
  const y = parseDecimal(b);
  return formatDecimal(x.digits * y.digits, x.scale + y.scale);
}

/** Round a decimal string to `places` with ROUND_HALF_UP (half away from zero). */
export function quantizeHalfUp(value, places) {
  const { digits, scale } = parseDecimal(value);
  if (scale <= places) {
    return formatDecimal(digits * 10n ** BigInt(places - scale), places);
  }
  const divisor = 10n ** BigInt(scale - places);
  const magnitude = digits < 0n ? -digits : digits;
  let quotient = magnitude / divisor;
  if ((magnitude % divisor) * 2n >= divisor) quotient += 1n;
  return formatDecimal(digits < 0n ? -quotient : quotient, places);
}

function divideByThousand(value) {
  const { digits, scale } = parseDecimal(value);
  return formatDecimal(digits, scale + 3);
}

/**
 * activity quantity × factor (kgCO2e per unit) × inclusion share, as accounting.factor_line does for a CO2e-only factor.
 * The units must already match: the demo never converts silently.
 */
export function calculateFactorLine({ quantity, unit, factorValue, factorUnit, share = '1' }) {
  if (unit !== factorUnit) {
    throw new Error(`Activity unit ${unit} does not match factor unit ${factorUnit}`);
  }
  const exactKg = multiplyDecimals(multiplyDecimals(quantity, factorValue), share);
  const emissionsKg = quantizeHalfUp(exactKg, KG_PLACES);
  return {
    emissionsKg,
    emissionsTonnes: quantizeHalfUp(divideByThousand(exactKg), TONNE_PLACES),
    formula: `${quantity} ${unit} × ${factorValue} kgCO2e/${factorUnit} × ${share} share = ${emissionsKg} kgCO2e`,
  };
}

export const BILL_DEMO_STAGES = [
  { id: 'ingest', evidence: ['document'] },
  { id: 'preprocess', evidence: ['document'] },
  { id: 'extract', evidence: ['account', 'period', 'previous', 'current', 'units'] },
  { id: 'evidence', evidence: ['units', 'period'] },
  { id: 'review', evidence: ['units'] },
  { id: 'factor', evidence: [] },
  { id: 'calculate', evidence: ['units'] },
  { id: 'ledger', evidence: [] },
  { id: 'report', evidence: [] },
];

// Fictional document. Field boxes are percentages of the rendered invoice, used to draw evidence highlights.
const INVOICE = {
  issuer: 'Sample Grid Utility Co. (fictional)',
  customer: 'Sample Spinning Mills Ltd. (fictional)',
  site: 'Savar Spinning Unit 1 [SAMPLE DATA]',
  documentId: 'DEMO-INV-2024-10-0001',
  account: 'DEMO-ACC-55120',
  meter: 'DEMO-MTR-0001',
  periodStart: '2024-10-01',
  periodEnd: '2024-10-31',
  issued: '2024-11-05',
  previousReadingKwh: '418200',
  currentReadingKwh: '450700',
  unitsKwh: '32500',
};

const FIELD_BOXES = {
  account: { top: 25.5, left: 6, width: 42, height: 7 },
  period: { top: 25.5, left: 52, width: 42, height: 7 },
  previous: { top: 49, left: 6, width: 88, height: 7 },
  current: { top: 57, left: 6, width: 88, height: 7 },
  units: { top: 66, left: 6, width: 88, height: 8.5 },
};

const ACTIVITY = {
  id: 'act-demo-1', activity_type: 'electricity', quantity: '32500.0000', unit: 'kWh',
  activity_start: '2024-10-01', activity_end: '2024-10-31',
};
const FACTOR = {
  id: 'fac-f-1', version: 1, kgco2e_per_unit: '0.634000', unit: 'kWh', region: 'BD-NATIONAL-GRID',
  factor_kind: 'grid_average', gwp_basis: 'AR6', source: 'DEMO PLACEHOLDER (not a published factor)',
};
const FACILITY = { name: 'Savar Spinning Unit 1 [SAMPLE DATA]', grid_region: 'BD-NATIONAL-GRID', operational_control: true };

export function buildBillDemo() {
  const activity = ACTIVITY;
  const factor = FACTOR;
  const facility = FACILITY;

  const line = calculateFactorLine({
    quantity: activity.quantity,
    unit: activity.unit,
    factorValue: factor.kgco2e_per_unit,
    factorUnit: factor.unit,
  });

  const provenance = createProvenanceContract({
    origin: PROVENANCE_ORIGINS.DEMO_FIXTURE,
    connectivity: CONNECTIVITY_STATES.UNCONFIGURED,
    observedAt: null,
    lineage: {
      sourceSystem: 'homepage-demonstration',
      methodology: METHODOLOGY_VERSION,
      factorVersion: `${factor.id}@v${factor.version}`,
      evidenceRef: INVOICE.documentId,
    },
  });

  return {
    isDemonstration: true,
    invoice: INVOICE,
    fieldBoxes: FIELD_BOXES,
    activity: {
      id: activity.id,
      type: activity.activity_type,
      quantity: activity.quantity,
      unit: activity.unit,
      periodStart: activity.activity_start,
      periodEnd: activity.activity_end,
      facility: facility.name,
      gridRegion: facility.grid_region,
      // Operational-control boundary (the demo period's method): the facility is in scope only with operational control.
      inBoundary: facility.operational_control,
    },
    factor: {
      id: factor.id,
      version: factor.version,
      value: factor.kgco2e_per_unit,
      unit: factor.unit,
      region: factor.region,
      kind: factor.factor_kind,
      gwpBasis: factor.gwp_basis,
      source: factor.source,
    },
    lines: [
      { scope: '2', method: 'location', ...line },
      { scope: '2', method: 'market', marketLevel: 'grid_average', ...line },
    ],
    totals: { scope2LocationTonnes: line.emissionsTonnes, scope2MarketTonnes: line.emissionsTonnes },
    disclosures: [{ code: 'MARKET_FALLBACK_GRID_AVERAGE', blocking: false }],
    methodologyVersion: METHODOLOGY_VERSION,
    provenance,
  };
}

/** SHA-256 of the demo invoice's canonical text, computed in the browser (the product hashes the uploaded file bytes). */
export async function digestDemoInvoice(invoice = INVOICE) {
  const canonical = JSON.stringify(invoice, Object.keys(invoice).sort());
  const bytes = new TextEncoder().encode(canonical);
  const hash = await globalThis.crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(hash), (b) => b.toString(16).padStart(2, '0')).join('');
}
