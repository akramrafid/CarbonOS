'use client';

import { useTranslation } from 'react-i18next';
import { SolarSun, SolarMoon, SolarMonitor } from './PremiumIcon';
import { useTheme } from '../../context/ThemeContext';

/** Light, dark, or what the device uses. */
export function ThemeToggle({ className = '' }) {
  const { t } = useTranslation();
  const { mode, setTheme } = useTheme();
  return (
    <div role="radiogroup" aria-label={t('a11y.themeMode')} className={`inline-flex gap-0.5 rounded-control border border-border-subtle p-0.5 ${className}`}>
      {[['light', SolarSun], ['dark', SolarMoon], ['system', SolarMonitor]].map(([id, Icon]) => {
        const selected = mode === id;
        return (
          <button key={id} type="button" role="radio" aria-checked={selected} aria-label={t('a11y.theme', { name: t(`a11y.${id}`) })} onClick={() => setTheme(id)}
            className={`inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-1.5 rounded-control px-3 text-ui transition-colors duration-micro ${selected ? 'bg-bg-elevated font-semibold text-fg-primary' : 'text-fg-secondary hover:text-fg-primary'}`}>
            <Icon size={15} aria-hidden="true" /><span>{t(`a11y.${id}`)}</span>
          </button>
        );
      })}
    </div>
  );
}

export default ThemeToggle;
