import en from './en.js';
import bn from './bn.js';

const COPY = { en, bn };

/** Marketing copy for an i18next language code; unknown languages fall back to English. */
export function getMarketingCopy(language) {
  const base = String(language || 'en').split('-')[0];
  return COPY[base] ?? en;
}

export { en, bn };
