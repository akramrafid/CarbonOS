'use client';

// Public footer: every link of footer.config.js once, language and theme, and what this product is.
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { chooseLanguage } from '../i18n';
import BrandLogo from './BrandLogo';
import { ThemeToggle } from './ui/ThemeToggle';
import { footerConfig } from '../config/footer.config';
import { BRAND } from '../config/brand';

export default function Footer() {
  const { t, i18n } = useTranslation();
  const { brand, cta, columns, contact } = footerConfig;
  const english = i18n.language !== 'bn';
  const showCta = usePathname() !== '/'; // the homepage ends with its own invitation
  return (
    <footer data-frame data-theme="dark" id="footer-section" aria-label={t('a11y.siteFooter')} className="border-t border-border-subtle bg-bg-canvas text-fg-primary">
      <div className="mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">
        {showCta && (
          <div className="flex flex-col gap-6 border-b border-border-subtle py-12 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-2xl">
              <h2 className="font-display text-h2 font-bold">{t(cta.titleKey)}</h2>
              <p className="mt-3 text-body text-fg-secondary">{t(cta.subtextKey)}</p>
            </div>
            <Link href={cta.to} className="inline-flex min-h-[48px] shrink-0 items-center justify-center rounded-control bg-accent px-6 text-body font-semibold text-fg-inverse transition-colors duration-micro hover:bg-accent-hover">{t(cta.buttonKey)}</Link>
          </div>
        )}
        <div className="grid gap-10 py-12 lg:grid-cols-[minmax(0,2fr)_minmax(0,5fr)]">
          <div className="space-y-4">
            <Link href={brand.homeRoute} aria-label={BRAND.homeLabel} className="inline-flex min-h-[44px] items-center"><BrandLogo variant="dark" heightClass="h-8" loading="lazy" /></Link>
            <p className="max-w-sm text-ui text-fg-secondary">{t(brand.missionKey)}</p>
            {contact.email && <a href={`mailto:${contact.email}`} className="text-ui text-accent underline underline-offset-4">{contact.email}</a>}
          </div>
          <nav aria-label={t('a11y.footerNav')} className="grid grid-cols-2 gap-x-6 gap-y-8 md:grid-cols-4">
            {columns.map((column) => (
              <div key={column.id} className="min-w-0">
                <h3 className="font-sans text-ui font-semibold">{t(column.titleKey)}</h3>
                <ul className="mt-2">
                  {column.links.map((link) => <li key={link.id}><Link href={link.to} className="flex min-h-[44px] items-center text-ui text-fg-secondary hover:text-fg-primary md:min-h-[32px]">{t(link.labelKey)}</Link></li>)}
                </ul>
              </div>
            ))}
          </nav>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-4 border-t border-border-subtle py-5 text-ui text-fg-muted">
          <p>&copy; {new Date().getFullYear()} {t(brand.copyrightEntityKey)}. {t('footer.rights')}</p>
          <div className="flex flex-wrap items-center gap-3">
            <button type="button" onClick={() => chooseLanguage(english ? 'bn' : 'en')} lang={english ? 'bn' : 'en'}
              className={`min-h-[44px] min-w-[44px] rounded-control px-3 text-fg-secondary hover:text-fg-primary ${english ? 'lang-toggle-bn' : ''}`}>{english ? 'বাংলা' : 'English'}</button>
            <ThemeToggle />
          </div>
        </div>
      </div>
    </footer>
  );
}
