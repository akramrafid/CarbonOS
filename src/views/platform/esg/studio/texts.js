// The texts of this section are their own bundle, as for Climate Intelligence. The measure library speaks English in the
// service; studioLibrary.bn.js holds its Bangla.
import { useTranslation } from 'react-i18next';
import i18n from '../../../../i18n';
import en from '../../../../content/ui/studio.en';
import bn from '../../../../content/ui/studio.bn';
import library from '../../../../content/ui/studioLibrary.bn';
import { about, money } from './studioModel';

i18n.addResourceBundle('en', 'studio', en);
i18n.addResourceBundle('bn', 'studio', bn);

/** A library entry in the reader's language: { name, how, limits, mv: { option, boundary, instruments, normalise } }. */
export function describeKind(entry, kind, language) {
  const translated = language === 'bn' && library[kind];
  if (translated) {
    const [option, boundary, instruments, normalise] = translated.mv;
    return { ...translated, mv: { option, boundary, instruments, normalise } };
  }
  return entry ? { name: entry.name, how: entry.mechanism, limits: entry.limits, mv: entry.mv } : { name: kind, how: '', limits: [], mv: {} };
}

/**
 * S: texts of this section. t: the workspace's shared texts. cash: an amount of money. unitOf: a unit in words; unitFor: the unit of an assumption.
 * reason: why something cannot be calculated, in one sentence.
 */
export function useStudioTexts({ library: entries = {}, currency = 'BDT', facilities = {}, measures = {}, units = {} } = {}) {
  const { t, i18n: { language } } = useTranslation();
  const { t: S } = useTranslation('studio');
  const kind = (id) => describeKind(entries[id], id, language);
  const cash = (v, exact = false) => money(v, currency, S('million'), exact);
  const unitOf = (unit) => (['yes/no', 'pattern'].includes(unit) ? '' : i18n.exists(`studio:unit.${unit}`) ? S(`unit.${unit}`, { currency }) : unit || '');
  const name = (id) => measures[id] || id;
  const reason = ({ code, key, carrier, facility_id: facility, id, low, high, needed, largest_pct: largest, within_budget_pct: within, ...rest }) => S(`reason.${code}`, {
    ...rest, key: key ? S(`input.${key}`) : '', carrier: carrier ? S(`carrier.${carrier}`) : '', facility: facilities[facility] || '', name: name(id), high,
    range: low === undefined ? '' : ` (${S('edit.range', { low, high })})`, needed: cash(needed, true), largest_pct: about(largest), within_budget_pct: about(within),
  });
  const undefinedOr = (figure, show) => (figure?.value === null || figure?.value === undefined ? S(`undefinedValue.${figure?.reason || 'NO_INVESTMENT'}`) : show(figure.value));
  const unitFor = (key) => unitOf(units[key]);
  return { S, t, language, kind, cash, unitOf, unitFor, reason, name, undefinedOr, facility: (id) => facilities[id] || id };
}
