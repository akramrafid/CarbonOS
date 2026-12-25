// The texts of carbon projects are their own bundle, as for the other sections. The refusals of its service arrive with it.
import { useTranslation } from 'react-i18next';
import i18n from '../../../../i18n';
import en from '../../../../content/ui/carbon.en';
import bn from '../../../../content/ui/carbon.bn';
import { formatDates } from '../../../../lib/format';
import { personName } from '../ui';

for (const [language, { errors, ...texts }] of [['en', en], ['bn', bn]]) {
  i18n.addResourceBundle(language, 'carbon', texts);
  i18n.addResourceBundle(language, 'refusals', errors);
}

export const CARBON = '/api/esg/carbon';

/** C: texts of this section. t: the workspace's shared texts. own(): a text the service sends in both languages. */
export function useCarbonTexts() {
  const { t, i18n: { language } } = useTranslation();
  const { t: C } = useTranslation('carbon');
  const code = (group, id, options) => (i18n.exists(`carbon:${group}.${id}`) ? C(`${group}.${id}`, options) : id);
  const figure = (key) => (i18n.exists(`carbon:figure.${key}`) ? C(`figure.${key}`) : t(`workspace.activity.${key}`, String(key)));
  const day = (from, to = from) => formatDates(from, to, language);
  return { C, t, language, code, day, figure, own: (texts) => texts?.[language] ?? texts?.en, who: (sub) => personName(sub, t), signed: (row) => C('by', { who: personName(row.created_by ?? row.actor, t), day: day(row.created_at) }) };
}
