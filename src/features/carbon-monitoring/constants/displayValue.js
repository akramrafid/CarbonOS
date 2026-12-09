// A missing value is shown as missing: never as zero and never as a sample figure.
export const NOT_AVAILABLE = 'Not available';

/**
 * @param {unknown} value
 * @param {(v: any) => string | number} [format]
 * @returns {string | number}
 */
export function showValue(value, format = (v) => v) {
  if (value === null || value === undefined || value === '' || (typeof value === 'number' && Number.isNaN(value))) return NOT_AVAILABLE;
  return format(value);
}

/** @param {unknown} value */
export const showNumber = (value) => showValue(value, (v) => Number(v).toLocaleString());
