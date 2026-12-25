'use client';

// Public header. Dark in both themes, like the frame of the workspace. Homepage sections are plain /#id links; the
// platform menu is the browser's own popover and the phone menu the product's one dialog.
import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { chooseLanguage } from '../i18n';
import { SolarChevronDown, SolarMenu, SolarMoon, SolarSun } from './ui/PremiumIcon';
import { useTheme } from '../context/ThemeContext';
import { BRAND } from '../config/brand';
import BrandLogo from './BrandLogo';
import { Dialog } from './ui/Dialog';

const LINKS = [['demo', '/#demo'], ['solutions', '/solutions'], ['methodology', '/company/framework-docs'], ['trust', '/company/trust']];
const PLATFORM = [
  ['coreWorkspace', [['carbonLedger', 'descCarbonLedger', '/platform/esg'], ['esgIntake', 'descEsgIntake', '/platform/esg?section=evidence'], ['reports', 'descReports', '/platform/esg?section=periods']]],
  ['fieldAndSystem', [['biomassHeatmap', 'descBiomassHeatmap', '/platform/esg?section=observatory'], ['cropCheck', 'descCropCheck', '/farmers-ai'], ['howItWorks', 'descHowItWorks', '/how-it-works'], ['technology', 'descTechnology', '/technology']]],
];
const target = 'inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-control text-fg-secondary transition-colors duration-micro hover:text-fg-primary';
const cta = 'inline-flex min-h-[44px] items-center justify-center rounded-control bg-accent px-4 text-ui font-semibold text-fg-inverse transition-colors duration-micro hover:bg-accent-hover';

export default function Navbar() {
  const { t, i18n } = useTranslation();
  const { theme, toggleTheme } = useTheme();
  const pathname = usePathname() || '/';
  const [menuPath, setMenuPath] = useState(null); // the page the menu was opened on: a new page closes it
  const english = i18n.language !== 'bn';
  const themeLabel = t(theme === 'dark' ? 'nav.toLight' : 'nav.toDark');
  const close = () => setMenuPath(null);
  const current = (href) => (href === pathname ? 'page' : undefined);

  const modules = (onClick) => PLATFORM.map(([group, items]) => (
    <div key={group} className="min-w-0">
      <p className="px-3 pb-1 text-caption text-fg-muted">{t(`nav.${group}`)}</p>
      <ul>
        {items.map(([key, description, href]) => (
          <li key={key}>
            <Link href={href} onClick={onClick} aria-current={current(href)} className="block rounded-control px-3 py-2 hover:bg-bg-elevated">
              <span className="block text-ui font-semibold text-fg-primary">{t(`nav.${key}`)}</span>
              <span className="block text-caption text-fg-secondary">{t(`nav.${description}`)}</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  ));

  return (
    <header data-frame data-theme="dark" data-component="public-header" className="sticky top-0 z-50 w-full border-b border-border-subtle bg-bg-canvas text-fg-primary">
      <nav aria-label={t('a11y.primaryNav')} className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
        <Link href="/" aria-label={BRAND.homeLabel} className="flex min-h-[44px] shrink-0 items-center"><BrandLogo variant="dark" heightClass="h-8" /></Link>
        <ul className="hidden items-center gap-1 lg:flex">
          <li>
            <button type="button" popoverTarget="platform-menu" className={`${target} gap-1 px-3 text-ui`}>{t('nav.platform')}<SolarChevronDown className="h-3.5 w-3.5" aria-hidden="true" /></button>
          </li>
          {LINKS.map(([key, href]) => <li key={key}><Link href={href} aria-current={current(href)} className={`${target} px-3 text-ui aria-[current=page]:font-semibold aria-[current=page]:text-fg-primary`}>{t(`nav.${key}`)}</Link></li>)}
        </ul>
        <div popover="auto" id="platform-menu" aria-label={t('nav.platform')} className="bottom-auto left-1/2 right-auto top-16 m-0 w-[min(44rem,calc(100vw-2rem))] -translate-x-1/2 rounded-surface border border-border-subtle bg-bg-surface p-4 text-fg-primary shadow-elevated">
          <div className="grid grid-cols-2 gap-4">{modules((e) => e.currentTarget.closest('[popover]')?.hidePopover())}</div>
        </div>
        <div className="flex shrink-0 items-center">
          <button type="button" onClick={() => chooseLanguage(english ? 'bn' : 'en')} lang={english ? 'bn' : 'en'} aria-label={english ? 'বাংলায় দেখুন' : 'EN: View in English'}
            className={`${target} px-2 text-ui font-medium ${english ? 'lang-toggle-bn' : ''}`}>{english ? 'বাংলা' : 'EN'}</button>
          <button type="button" id="theme-toggle-btn" onClick={toggleTheme} aria-label={themeLabel} title={themeLabel} className={target}>
            {theme === 'dark' ? <SolarSun className="h-[18px] w-[18px]" /> : <SolarMoon className="h-[18px] w-[18px]" />}
          </button>
          <Link href="/platform/esg" className={`${target} hidden whitespace-nowrap px-3 text-ui sm:inline-flex`}>{t('nav.signIn')}</Link>
          <Link href="/pilot" aria-current={current('/pilot')} className={`${cta} ml-2 max-lg:hidden`}>{t('nav.requestPilot')}</Link>
          <button type="button" onClick={() => setMenuPath(pathname)} aria-label={t('nav.openMenu')} className={`${target} lg:hidden`}><SolarMenu className="h-5 w-5" /></button>
        </div>
      </nav>
      {menuPath === pathname && (
        <Dialog side="left" title={t('a11y.mobileMenu')} onClose={close} bodyClass="space-y-5 px-3 py-4"
          footer={<div className="grid w-full grid-cols-2 gap-3 pb-[env(safe-area-inset-bottom,0px)]"><Link href="/platform/esg" onClick={close} className={`${target} border border-border-strong text-ui`}>{t('nav.signIn')}</Link><Link href="/pilot" onClick={close} className={cta}>{t('nav.requestPilot')}</Link></div>}>
          <ul>{LINKS.map(([key, href]) => <li key={key}><Link href={href} onClick={close} aria-current={current(href)} className="flex min-h-[44px] items-center rounded-control px-3 text-body font-medium text-fg-primary hover:bg-bg-elevated">{t(`nav.${key}`)}</Link></li>)}</ul>
          {modules(close)}
        </Dialog>
      )}
    </header>
  );
}
