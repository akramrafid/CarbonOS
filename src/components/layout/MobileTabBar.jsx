'use client';

import { Suspense } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { SolarMenu, PremiumIcon } from '../ui/PremiumIcon';
import { navConfig, isNavItemActive } from '../../config/nav.config';
import { useWorkspace } from '../../context/WorkspaceContext';
import { WithActiveSection } from './navParts';

// The four destinations used most on a phone, with short labels; everything else is under "More".
const PRIMARY_TABS = [
  ['workspace-overview', 'nav.short.overview', 'Overview'],
  ['workspace-ledger', 'nav.short.ledger', 'Ledger'],
  ['workspace-evidence', 'nav.short.evidence', 'Evidence'],
  ['workspace-observatory', 'nav.short.atlas', 'Atlas'],
];
// Who works at single facilities has other pages.
const FACILITY_TABS = [
  ['workspace-monitoring', 'nav.short.monitoring', 'Meters'],
  ['workspace-evidence', 'nav.short.evidence', 'Evidence'],
  ['workspace-settings', 'nav.short.settings', 'Settings'],
];
const ITEMS_BY_ID = Object.fromEntries(navConfig.groups.flatMap((group) => group.items.map((item) => [item.id, item])));

/**
 * Mobile bottom tab bar (<768px): four primary destinations plus a "More" trigger for the full drawer.
 */
export function MobileTabBar({ onOpenDrawer }) {
  const { t } = useTranslation();
  const pathname = usePathname() || '/';

  return (
    <nav
      aria-label={t('a11y.mobileBottom')}
      data-frame
      data-theme="dark"
      className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-bg-canvas border-t border-border-subtle flex items-center justify-around px-2 pt-1 pb-[max(0.5rem,env(safe-area-inset-bottom,0.5rem))] shrink-0"
    >
      <Suspense fallback={<Tabs pathname={pathname} sectionId={null} />}>
        <WithActiveSection>{(sectionId) => <Tabs pathname={pathname} sectionId={sectionId} />}</WithActiveSection>
      </Suspense>

      <button
        type="button"
        onClick={onOpenDrawer}
        aria-label={t('nav.openMore')}
        className="flex flex-col items-center justify-center flex-1 py-1 px-1 rounded-control min-h-[48px] text-caption font-medium text-fg-muted hover:text-fg-primary transition-colors"
      >
        <div className="p-1 rounded-control">
          <SolarMenu className="w-5 h-5" aria-hidden="true" />
        </div>
        <span className="truncate mt-0.5">{t('nav.more')}</span>
      </button>
    </nav>
  );
}

function Tabs({ pathname, sectionId }) {
  const { t } = useTranslation();
  const tabs = useWorkspace()?.permissions?.includes('facility_only') ? FACILITY_TABS : PRIMARY_TABS;
  return tabs.map(([id, labelKey, fallback]) => {
    const item = ITEMS_BY_ID[id];
    const isActive = isNavItemActive(item, pathname, sectionId);
    return (
      <Link
        key={id}
        href={item.route}
        prefetch={false}
        aria-current={isActive ? 'page' : undefined}
        className={`flex flex-col items-center justify-center flex-1 py-1 px-1 rounded-control min-h-[48px] text-caption font-medium transition-colors ${
          isActive ? 'font-semibold text-fg-primary' : 'text-fg-muted hover:text-fg-primary'
        }`}
      >
        <div className={`p-1 rounded-control ${isActive ? 'text-accent' : ''}`}>
          <PremiumIcon name={item.icon} className="w-5 h-5" />
        </div>
        <span className="truncate mt-0.5">{t(labelKey, fallback)}</span>
      </Link>
    );
  });
}

export default MobileTabBar;
