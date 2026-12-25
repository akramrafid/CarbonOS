// The texts of the monitoring pages are their own bundle, as for the other sections. Refusals of the service are in workspace.errors.
import { useTranslation } from 'react-i18next';
import i18n from '../../../../i18n';
import en from '../../../../content/ui/monitoring.en';
import bn from '../../../../content/ui/monitoring.bn';
import { at } from './monitoringModel';

i18n.addResourceBundle('en', 'monitoring', en);
i18n.addResourceBundle('bn', 'monitoring', bn);

export const METERS = '/api/esg/meters';

/** M: texts of this section. t: the workspace's shared texts. when(): an instant on the clocks of the facility. */
export function useMonitoringTexts() {
  const { t, i18n: { language } } = useTranslation();
  const { t: M } = useTranslation('monitoring');
  const code = (group, id, options) => (i18n.exists(`monitoring:${group}.${id}`) ? M(`${group}.${id}`, options) : id);
  return { M, t, language, code, when: (iso, zone, detail) => at(iso, zone, language, detail) };
}
