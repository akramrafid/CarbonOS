// The texts of the Compliance Command Center are their own bundle, as for the Decarbonization Studio. What the service words itself
// (requirements, fields, facts) arrives in both languages; codes get their sentence here.
import { useTranslation } from 'react-i18next';
import i18n from '../../../../i18n';
import en from '../../../../content/ui/compliance.en';
import bn from '../../../../content/ui/compliance.bn';

for (const [language, { errors, audit, ...own }] of Object.entries({ en, bn })) {
  i18n.addResourceBundle(language, 'compliance', own);
  i18n.addResourceBundle(language, 'translation', { workspace: { errors, audit } }, true, false); // refusals and history use the workspace's own words
}

export const API = '/api/esg/compliance';
export const NETWORK = '/api/esg/suppliers';

/** C: texts of this section. t: the workspace's shared texts. own(x, key): a text the service gives in both languages. */
export function useComplianceTexts() {
  const { t, i18n: { language } } = useTranslation();
  const { t: C } = useTranslation('compliance');
  const own = (x, key) => (language === 'bn' && x?.[`${key}_bn`]) || x?.[key] || '';
  const word = (x) => x?.[language === 'bn' ? 'bn' : 'en'] || x?.en || '';
  const code = (group, id, options) => (i18n.exists(`compliance:${group}.${id}`) ? C(`${group}.${id}`, options) : id);
  /** "entry:plan" in words; `fields` comes with the overview. */
  const need = (id, fields = {}) => {
    const [kind, key] = String(id).split(':');
    return kind === 'entry' ? word(fields[key]) || key : code(kind, key);
  };
  return { C, t, language, own, word, code, need };
}
