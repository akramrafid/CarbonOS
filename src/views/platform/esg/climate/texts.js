// The texts of this section are its own bundle: public pages do not download them. Both languages arrive with the
// section, so a switch of the language needs nothing more.
import { useTranslation } from 'react-i18next';
import i18n from '../../../../i18n';
import en from '../../../../content/ui/climate.en';
import bn from '../../../../content/ui/climate.bn';
import { formatMonths } from '../../../../lib/format';
import { monthEnd } from './climateModel';

i18n.addResourceBundle('en', 'climate', en);
i18n.addResourceBundle('bn', 'climate', bn);

/** C: texts of this section. t: the workspace's shared texts. month: "Jun 2026". */
export function useClimateTexts() {
  const { t, i18n: { language } } = useTranslation();
  const { t: C } = useTranslation('climate');
  const month = (m) => (m ? formatMonths(m, monthEnd(m), language) : '—');
  const activity = (kind) => t(`workspace.activity.${kind}`, kind);
  return { t, C, language, month, activity };
}
