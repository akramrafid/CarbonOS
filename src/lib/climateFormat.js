/**
 * CarbonOS Climate & Accounting Formatting Foundation (Task J)
 *
 * Rules Enforced:
 * - NEVER render missing / null / undefined / NaN observations as 0.
 * - NEVER invent uncertainty or confidence values when absent.
 * - Always preserve tabular numeric clarity and explicit units.
 */

export const MISSING_VALUE_DISPLAY = '—';

export function isValidNumeric(value) {
  if (value === null || value === undefined || value === '') return false;
  const n = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(n);
}

export function formatNumber(value, { decimals = 2, locale = 'en-US' } = {}) {
  if (!isValidNumeric(value)) return MISSING_VALUE_DISPLAY;
  const n = Number(value);
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(n);
}

export function formatEmissions(value, { unit = 'tCO2e', decimals = 3, locale = 'en-US' } = {}) {
  if (!isValidNumeric(value)) {
    return { text: MISSING_VALUE_DISPLAY, unit, missing: true, accessibleLabel: `No ${unit} observation recorded` };
  }
  const formatted = formatNumber(value, { decimals, locale });
  return {
    text: `${formatted} ${unit}`,
    valueText: formatted,
    unit,
    missing: false,
    accessibleLabel: `${formatted} ${unit}`,
  };
}

export function formatEnergy(value, { unit = 'MWh', decimals = 2, locale = 'en-US' } = {}) {
  if (!isValidNumeric(value)) {
    return { text: MISSING_VALUE_DISPLAY, unit, missing: true };
  }
  const formatted = formatNumber(value, { decimals, locale });
  return { text: `${formatted} ${unit}`, valueText: formatted, unit, missing: false };
}

export function formatWater(value, { unit = 'm³', decimals = 1, locale = 'en-US' } = {}) {
  if (!isValidNumeric(value)) {
    return { text: MISSING_VALUE_DISPLAY, unit, missing: true };
  }
  const formatted = formatNumber(value, { decimals, locale });
  return { text: `${formatted} ${unit}`, valueText: formatted, unit, missing: false };
}

export function formatCurrency(value, { currency = 'BDT', locale = 'en-US', decimals = 0 } = {}) {
  if (!isValidNumeric(value)) {
    return { text: MISSING_VALUE_DISPLAY, currency, missing: true };
  }
  const n = Number(value);
  try {
    const text = new Intl.NumberFormat(locale, {
      style: 'currency',
      currency,
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }).format(n);
    return { text, currency, missing: false };
  } catch {
    const formatted = formatNumber(n, { decimals, locale });
    return { text: `${currency} ${formatted}`, currency, missing: false };
  }
}

export function formatPercent(value, { decimals = 1, signed = false, locale = 'en-US' } = {}) {
  if (!isValidNumeric(value)) return MISSING_VALUE_DISPLAY;
  const n = Number(value);
  const sign = signed && n > 0 ? '+' : '';
  return `${sign}${formatNumber(n, { decimals, locale })}%`;
}

export function formatUncertaintyRange(value, uncertaintyPct, { unit = 'tCO2e', decimals = 2, locale = 'en-US' } = {}) {
  if (!isValidNumeric(value)) {
    return { text: 'Observation missing', quantified: false };
  }
  if (!isValidNumeric(uncertaintyPct)) {
    return { text: 'Uncertainty not quantified', quantified: false };
  }
  const base = Number(value);
  const pct = Math.abs(Number(uncertaintyPct));
  const delta = (base * pct) / 100;
  const low = Math.max(0, base - delta);
  const high = base + delta;
  return {
    quantified: true,
    pctText: `±${formatNumber(pct, { decimals: 1, locale })}%`,
    rangeText: `${formatNumber(low, { decimals, locale })}–${formatNumber(high, { decimals, locale })} ${unit}`,
    text: `±${formatNumber(pct, { decimals: 1, locale })}% (${formatNumber(low, { decimals, locale })}–${formatNumber(high, { decimals, locale })} ${unit})`,
  };
}

export function formatIsoDate(value, { locale = 'en-US' } = {}) {
  if (!value) return MISSING_VALUE_DISPLAY;
  const d = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(d.getTime())) return MISSING_VALUE_DISPLAY;
  return new Intl.DateTimeFormat(locale, {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    timeZone: 'UTC',
  }).format(d);
}

/**
 * Color-vision-accessible series specification pairing CSS semantic tokens
 * with non-color visual discriminators (pattern & marker shape).
 */
export const SCOPE_SERIES_SPEC = {
  scope1: {
    id: 'scope1',
    label: 'Scope 1 (Direct)',
    shortLabel: 'S1',
    cssVar: 'var(--color-scope-1)',
    dashArray: 'none',
    marker: 'square',
  },
  scope2_location: {
    id: 'scope2_location',
    label: 'Scope 2 (Location)',
    shortLabel: 'S2-Loc',
    cssVar: 'var(--color-scope-2)',
    dashArray: '6 3',
    marker: 'circle',
  },
  scope2_market: {
    id: 'scope2_market',
    label: 'Scope 2 (Market)',
    shortLabel: 'S2-Mkt',
    cssVar: 'var(--color-viz-series-1)',
    dashArray: '2 2',
    marker: 'diamond',
  },
  scope3: {
    id: 'scope3',
    label: 'Scope 3 (Value Chain)',
    shortLabel: 'S3',
    cssVar: 'var(--color-scope-3)',
    dashArray: '8 4 2 4',
    marker: 'triangle',
  },
};
