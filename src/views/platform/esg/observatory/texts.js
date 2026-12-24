// The texts of the Earth Observatory are their own bundle, as for the other sections. Codes of the service get their sentence here.
import { useTranslation } from 'react-i18next';
import i18n from '../../../../i18n';
import en from '../../../../content/ui/observatory.en';
import bn from '../../../../content/ui/observatory.bn';
import { formatDates, formatQuantity } from '../../../../lib/format';

i18n.addResourceBundle('en', 'observatory', en);
i18n.addResourceBundle('bn', 'observatory', bn);

export const GEO = '/api/esg/geo';

/** G: texts of this section. t: the workspace's shared texts. */
export function useObservatoryTexts() {
  const { t, i18n: { language } } = useTranslation();
  const { t: G } = useTranslation('observatory');
  const code = (group, id, options) => (i18n.exists(`observatory:${group}.${id}`) ? G(`${group}.${id}`, options) : id);
  return {
    G, t, language, code,
    day: (date) => formatDates(date, date, language),
    siteName: (site) => (language === 'bn' && site.content.name_bn) || site.title,
    list: (key, options) => G(key, { returnObjects: true, ...options }),
    percent: (share) => (share == null ? '—' : String(Math.round(share * 100))),
  };
}

export const hectares = (ha) => (ha == null ? '—' : formatQuantity(ha < 10 ? Math.round(ha * 10) / 10 : Math.round(ha)));
export const twoPlaces = (v) => (v == null ? '—' : v.toFixed(2));
