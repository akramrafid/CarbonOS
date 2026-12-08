'use client';

import { useTranslation } from 'react-i18next';
import { getMarketingCopy } from '../../content/marketing';

/** Marketing copy for the current UI language; re-renders when the language toggle changes it. */
export function useMarketingCopy() {
  const { i18n } = useTranslation();
  return getMarketingCopy(i18n.language);
}

/** Replace {name} placeholders in a copy string. */
export function fillTemplate(template, values) {
  return template.replace(/\{(\w+)\}/g, (match, key) => (key in values ? String(values[key]) : match));
}
