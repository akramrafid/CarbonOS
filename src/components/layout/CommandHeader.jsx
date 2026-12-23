'use client';

// One header for the workspace: where you are, search, what waits for review, language, theme, account.
// Who is signed in comes from the open workspace only. The two menus use the browser's popover: Escape and a click
// outside close them, and the focus returns to the button.
import { Fragment, Suspense } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { chooseLanguage } from '../../i18n';
import { SolarBell, SolarChevronRight, SolarMenu, SolarMoon, SolarSearch, SolarSun, SolarUsers } from '../ui/PremiumIcon';
import { sectionHref } from '../../config/workspaceSections';
import { getBreadcrumbs } from '../../config/nav.config';
import { BRAND } from '../../config/brand';
import { useWorkspace } from '../../context/WorkspaceContext';
import { useTheme } from '../../context/ThemeContext';
import { reviewQueueTotal } from '../../views/platform/esg/reviewQueue';
import { clearAllUserStorage } from '../../lib/safeStorage';
import { signOut } from '../../lib/esgAuth';
import BrandLogo from '../BrandLogo';
import { StatusChip } from '../ui/StatusChip';
import { ThemeToggle } from '../ui/ThemeToggle';
import { WithActiveSection } from './navParts';

const iconButton = 'relative flex min-h-[44px] min-w-[44px] items-center justify-center rounded-control text-fg-secondary transition-colors duration-micro hover:bg-bg-elevated hover:text-fg-primary';
const popover = 'fixed inset-x-3 bottom-auto top-16 m-0 rounded-surface border border-border-subtle bg-bg-surface p-3 text-ui text-fg-primary shadow-elevated sm:left-auto sm:right-4 sm:w-80';
const menuLink = 'flex min-h-[44px] items-center justify-between gap-3 rounded-control px-2 text-fg-secondary hover:bg-bg-elevated hover:text-fg-primary';
const closeMenu = (e) => e.currentTarget.closest('[popover]')?.hidePopover();

/** What the figures on screen are: demonstration data, the organisation's own, or none because the service is away. */
function DataStatus({ workspace }) {
  const { t } = useTranslation();
  if (workspace.connection === 'unreachable') return <StatusChip tone="danger">{t('nav.connection.unreachable')}</StatusChip>;
  return <StatusChip tone={workspace.isDemo ? 'waiting' : 'success'}>{t(workspace.isDemo ? 'nav.connection.demo' : 'nav.connection.live')}</StatusChip>;
}

export function CommandHeader({ onOpenMenu, onOpenPalette }) {
  const { t, i18n } = useTranslation();
  const { theme, toggleTheme } = useTheme();
  const workspace = useWorkspace();
  const pathname = usePathname() || '/';
  const themeLabel = t(theme === 'dark' ? 'nav.toLight' : 'nav.toDark');
  const english = i18n.language === 'en';
  return (
    <header data-frame data-theme="dark" className="sticky top-0 z-40 flex h-14 min-w-0 items-center justify-between gap-2 border-b border-border-subtle bg-bg-canvas px-2 sm:px-4 xl:px-6">
      <div className="flex min-w-0 items-center gap-1">
        <button type="button" onClick={onOpenMenu} aria-label={t('nav.openMenu')} className={`${iconButton} md:hidden`}><SolarMenu className="h-5 w-5" /></button>
        <Link href="/" aria-label={BRAND.homeLabel} className="flex min-h-[44px] items-center px-1 md:hidden"><BrandLogo variant="mark-dark" heightClass="h-6" loading="lazy" /></Link>
        <Suspense fallback={<Breadcrumbs crumbs={getBreadcrumbs(pathname)} />}>
          <WithActiveSection>{(sectionId) => <Breadcrumbs crumbs={getBreadcrumbs(pathname, sectionId)} />}</WithActiveSection>
        </Suspense>
      </div>
      <div className="flex shrink-0 items-center gap-0.5 sm:gap-1">
        {workspace && <div className="mr-3 hidden xl:block"><DataStatus workspace={workspace} /></div>}
        <button type="button" onClick={onOpenPalette} aria-keyshortcuts="Meta+K Control+K" title={t('nav.searchPlaceholder')}
          className="flex min-h-[44px] min-w-[44px] items-center justify-center gap-2 rounded-control text-fg-secondary hover:bg-bg-elevated hover:text-fg-primary lg:min-h-[36px] lg:w-56 lg:justify-start lg:border lg:border-border-subtle lg:bg-bg-surface lg:px-3">
          <SolarSearch className="h-4 w-4" aria-hidden="true" />
          <span className="sr-only text-ui lg:not-sr-only">{t('nav.search')}</span>
          <kbd aria-hidden="true" className="ml-auto hidden rounded px-1.5 text-caption lg:inline">⌘K</kbd>
        </button>
        <ReviewQueue workspace={workspace} />
        <button type="button" onClick={() => chooseLanguage(english ? 'bn' : 'en')} lang={english ? 'bn' : 'en'} aria-label={english ? 'বাংলায় দেখুন' : 'EN: View in English'}
          className={`${iconButton} px-2 text-ui font-medium ${english ? 'lang-toggle-bn' : ''}`}>{english ? 'বাংলা' : 'EN'}</button>
        <button type="button" onClick={toggleTheme} aria-label={themeLabel} title={themeLabel} className={`${iconButton} max-sm:hidden`}>
          {theme === 'dark' ? <SolarSun className="h-[18px] w-[18px]" /> : <SolarMoon className="h-[18px] w-[18px]" />}
        </button>
        <Account workspace={workspace} />
      </div>
    </header>
  );
}

function ReviewQueue({ workspace }) {
  const { t } = useTranslation();
  const queue = workspace?.reviewQueue || null; // no workspace: there is no queue to show
  const total = reviewQueueTotal(queue);
  const Q = (key, options) => t(`nav.reviewQueue.${key}`, options);
  return (
    <>
      <button type="button" popoverTarget="review-queue" aria-label={total > 0 ? Q('openWithCount', { count: total }) : Q('open')} className={iconButton}>
        <SolarBell className="h-[18px] w-[18px]" />
        {total > 0 && <span aria-hidden="true" className="absolute right-0.5 top-1 min-w-[18px] rounded-pill bg-accent px-1 text-center text-caption font-bold leading-[18px] tabular-nums text-fg-inverse">{total > 99 ? '99+' : total}</span>}
      </button>
      <div popover="auto" id="review-queue" role="dialog" aria-label={Q('title')} className={popover}>
        <p className="px-2 pb-2 font-semibold">{Q('title')}</p>
        {!workspace ? (
          <p className="px-2 text-fg-secondary">{Q('noWorkspace')} <Link href={sectionHref('overview')} onClick={closeMenu} className="font-semibold text-accent underline underline-offset-2">{Q('openWorkspace')}</Link></p>
        ) : !queue ? <p className="px-2 text-fg-secondary">{Q('unavailable')}</p> : (
          <ul>
            {[['activities', 'ledger', { status: 'SUBMITTED' }], ['scope3', 'supply-chain', { status: 'SUBMITTED' }], ['metrics', 'metrics'], ['factors', 'factors']].map(([key, section, params]) => (
              <li key={key}>
                <Link href={sectionHref(section, params)} onClick={closeMenu} className={menuLink}>
                  <span>{Q(key)}</span>
                  <span className={`font-bold tabular-nums ${queue[key] > 0 ? 'text-fg-primary' : 'text-fg-muted'}`} title={queue[key] == null ? Q('countUnknown') : undefined}>{queue[key] ?? '—'}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
        {workspace && !workspace.permissions?.includes('review') && <p className="mt-2 border-t border-border-subtle px-2 pt-2 text-caption text-fg-muted">{Q('notReviewer')}</p>}
      </div>
    </>
  );
}

function Account({ workspace }) {
  const { t } = useTranslation();
  const router = useRouter();
  const role = workspace ? t(`nav.roles.${workspace.role}`) : t('nav.session.none');
  const may = (permission) => workspace?.permissions?.includes(permission);
  const leave = async (e) => {
    closeMenu(e);
    clearAllUserStorage();
    try { await signOut(); } catch { router.push('/'); }
  };
  return (
    <>
      <button type="button" popoverTarget="account-menu" data-auth-mode={workspace ? (workspace.isDemo ? 'demo' : 'authenticated') : 'guest'} className={`${iconButton} gap-2 px-2`}>
        <SolarUsers className="h-[18px] w-[18px]" />
        <span className="sr-only text-ui font-medium lg:not-sr-only">{role}</span>
      </button>
      <div popover="auto" id="account-menu" className={popover}>
        <div className="border-b border-border-subtle px-2 pb-3">
          <p className="font-semibold">{role}</p>
          {workspace && <><p className="truncate text-caption text-fg-secondary">{workspace.organizationName}</p><div className="mt-2"><DataStatus workspace={workspace} /></div></>}
        </div>
        <div className="flex justify-center py-3"><ThemeToggle /></div>
        {[['settings', true], ['team', may('admin')], ['audit', may('review')]].filter(([, show]) => show).map(([id]) => (
          <Link key={id} href={sectionHref(id)} onClick={closeMenu} className={menuLink}>{t(`workspace.sections.${id}`)}</Link>
        ))}
        {workspace && <button type="button" onClick={leave} className={`${menuLink} w-full text-left`}>{t('workspace.settings.signOut')}</button>}
      </div>
    </>
  );
}

function Breadcrumbs({ crumbs }) {
  const { t } = useTranslation();
  return (
    <nav aria-label={t('a11y.breadcrumb')} className="hidden min-w-0 items-center gap-1.5 text-ui text-fg-muted sm:flex">
      {crumbs.map((crumb, i) => {
        const label = crumb.labelKey ? t(crumb.labelKey, crumb.label) : crumb.label;
        return (
          <Fragment key={(crumb.route || crumb.label) + i}>
            {i > 0 && <SolarChevronRight className={`h-3 w-3 shrink-0 ${crumb.isCurrent ? '' : 'max-lg:hidden'}`} />}
            {crumb.isCurrent ? <span aria-current="page" className="truncate font-semibold text-fg-primary">{label}</span>
              : crumb.route ? <Link href={crumb.route} className="truncate hover:text-fg-primary">{label}</Link>
                : <span className="truncate max-lg:hidden">{label}</span>}
          </Fragment>
        );
      })}
    </nav>
  );
}

export default CommandHeader;
