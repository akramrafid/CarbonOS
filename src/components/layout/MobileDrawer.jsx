'use client';

// The full navigation on a phone, in the same groups as the rail.
import { Suspense } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { PremiumIcon, SolarExternalLink } from '../ui/PremiumIcon';
import { Dialog } from '../ui/Dialog';
import { isNavItemActive } from '../../config/nav.config';
import { NavStatusChip, WithActiveSection, WorkspaceStatusCard, useNavGroups } from './navParts';

export function MobileDrawer({ onClose }) {
  const { t } = useTranslation();
  const pathname = usePathname() || '/';
  return (
    <Dialog side="left" data-theme="dark" title={t('a11y.mobileMenu')} onClose={onClose} bodyClass="px-3 py-4"
      footer={(
        <div className="flex w-full items-end justify-between gap-3 pb-[env(safe-area-inset-bottom,0px)]">
          <WorkspaceStatusCard />
          <Link href="/" onClick={onClose} className="flex min-h-[44px] shrink-0 items-center gap-1.5 text-ui text-fg-secondary hover:text-fg-primary">{t('nav.exitToSite')} <SolarExternalLink className="h-3.5 w-3.5" /></Link>
        </div>
      )}>
      <Suspense fallback={<Groups pathname={pathname} sectionId={null} onClose={onClose} />}>
        <WithActiveSection>{(sectionId) => <Groups pathname={pathname} sectionId={sectionId} onClose={onClose} />}</WithActiveSection>
      </Suspense>
    </Dialog>
  );
}

function Groups({ pathname, sectionId, onClose }) {
  const { t } = useTranslation();
  return (
    <nav aria-label={t('nav.primary')} className="space-y-5">
      {useNavGroups().map((group) => (
        <div key={group.id}>
          <h3 className="px-3 pb-1 font-sans text-caption font-normal tracking-normal text-fg-muted">{t(group.titleKey, group.title)}</h3>
          <ul>
            {group.items.map((item) => {
              const isActive = isNavItemActive(item, pathname, sectionId);
              return (
                <li key={item.id}>
                  <Link href={item.route} onClick={onClose} aria-current={isActive ? 'page' : undefined}
                    className={`flex min-h-[44px] items-center gap-3 rounded-control px-3 text-ui ${isActive ? 'bg-bg-elevated font-semibold text-fg-primary' : 'text-fg-secondary hover:bg-bg-elevated'}`}>
                    <PremiumIcon name={item.icon} className={`h-[18px] w-[18px] shrink-0 ${isActive ? 'text-accent' : 'text-fg-muted'}`} />
                    <span className="flex-1 leading-snug">{t(item.labelKey, item.label)}</span>
                    <NavStatusChip capability={item.capability} />
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}

export default MobileDrawer;
