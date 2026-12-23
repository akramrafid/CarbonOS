'use client';

// The workspace's navigation: full (272 px) or folded to icons with tooltips (72 px). Items the signed-in role cannot
// open are hidden (the API still enforces access); the current item follows the route and `?section=`.
import { Suspense, memo, useEffect, useRef } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { SolarChevronLeft, SolarChevronRight, SolarExternalLink, PremiumIcon } from '../ui/PremiumIcon';
import { isNavItemActive } from '../../config/nav.config';
import { BRAND } from '../../config/brand';
import BrandLogo from '../BrandLogo';
import { Tooltip } from '../ui/Tooltip';
import { getPrefersReducedMotion } from '../../lib/motion';
import { NavStatusChip, WithActiveSection, WorkspaceStatusCard, useNavGroups } from './navParts';

const footButton = 'flex min-h-[36px] min-w-[36px] items-center justify-center rounded-control text-fg-muted transition-colors hover:bg-bg-elevated hover:text-fg-primary';

export const NavigationRail = memo(function NavigationRail({ collapsed, pending = false, onToggleCollapse }) {
  const pathname = usePathname() || '/';
  const { t } = useTranslation();
  const fold = t(collapsed ? 'nav.expandSidebar' : 'nav.collapseSidebar');
  return (
    <aside aria-label={t('a11y.dashboardNav')} data-frame data-theme="dark" data-sidebar-pending={pending || undefined}
      className={`sticky top-0 z-40 hidden h-screen min-w-0 shrink-0 select-none flex-col border-r border-border-subtle bg-bg-canvas md:flex ${pending ? '' : 'transition-[width] duration-standard motion-reduce:transition-none'} ${collapsed ? 'w-rail-slim' : 'w-rail'}`}>
      <Link href="/" aria-label={BRAND.homeLabel} className={`flex h-14 shrink-0 items-center rounded-control ${collapsed ? 'justify-center' : 'px-5'}`}>
        <BrandLogo variant={collapsed ? 'mark-dark' : 'dark'} heightClass={collapsed ? 'h-7' : 'h-8'} loading="lazy" />
      </Link>
      <Suspense fallback={<Groups collapsed={collapsed} pathname={pathname} sectionId={null} />}>
        <WithActiveSection>{(sectionId) => <Groups collapsed={collapsed} pathname={pathname} sectionId={sectionId} />}</WithActiveSection>
      </Suspense>
      <div className={`flex shrink-0 border-t border-border-subtle p-3 ${collapsed ? 'flex-col items-center gap-1' : 'items-end gap-1'}`}>
        {!collapsed && <div className="min-w-0 flex-1 pl-2"><WorkspaceStatusCard /></div>}
        <Tooltip content={t('nav.exitToSite')} position={collapsed ? 'right' : 'top'}>
          <Link href="/" aria-label={t('nav.exitToSite')} className={footButton}><SolarExternalLink className="h-4 w-4" /></Link>
        </Tooltip>
        <Tooltip content={fold} position={collapsed ? 'right' : 'top'}>
          <button type="button" onClick={onToggleCollapse} aria-label={fold} className={footButton}>
            {collapsed ? <SolarChevronRight className="h-4 w-4" /> : <SolarChevronLeft className="h-4 w-4" />}
          </button>
        </Tooltip>
      </div>
    </aside>
  );
});

function Groups({ collapsed, pathname, sectionId }) {
  const { t } = useTranslation();
  const groups = useNavGroups();
  const active = useRef(null);
  useEffect(() => {
    active.current?.scrollIntoView({ block: 'nearest', behavior: getPrefersReducedMotion() ? 'auto' : 'smooth' });
  }, [pathname, sectionId, collapsed]);

  return (
    <nav aria-label={t('nav.primary')} className="min-w-0 flex-1 space-y-5 overflow-y-auto px-3 py-3 [mask-image:linear-gradient(to_bottom,transparent,black_12px,black_calc(100%-12px),transparent)] [scrollbar-width:none]">
      {groups.map((group) => (
        <div key={group.id} className={collapsed ? 'border-t border-border-subtle pt-3 first:border-0 first:pt-0' : ''}>
          {!collapsed && <p className="px-3 pb-1.5 text-caption text-fg-muted">{t(group.titleKey, group.title)}</p>}
          <ul className="space-y-0.5">
            {group.items.map((item) => (
              <RailItem key={item.id} item={item} collapsed={collapsed} isActive={isNavItemActive(item, pathname, sectionId)} activeRef={active} />
            ))}
          </ul>
        </div>
      ))}
    </nav>
  );
}

function RailItem({ item, collapsed, isActive, activeRef }) {
  const { t } = useTranslation();
  const label = t(item.labelKey, item.label);
  // Folded, only the icon is visible, so the label must be the link's accessible name (the tooltip is visual only).
  const link = (
    <Link href={item.route} ref={isActive ? activeRef : undefined} aria-current={isActive ? 'page' : undefined} aria-label={collapsed ? label : undefined}
      className={`relative flex min-h-[38px] w-full min-w-0 items-center gap-3 rounded-control px-3 py-1.5 text-ui transition-colors duration-micro ${isActive
        ? 'bg-bg-elevated font-semibold text-fg-primary before:absolute before:inset-y-2 before:left-0 before:w-0.5 before:rounded-pill before:bg-accent'
        : 'text-fg-secondary hover:bg-bg-surface hover:text-fg-primary'} ${collapsed ? 'justify-center px-0' : ''}`}>
      <PremiumIcon name={item.icon} className={`h-[18px] w-[18px] shrink-0 ${isActive ? 'text-accent' : 'text-fg-muted'}`} />
      {!collapsed && <span className="min-w-0 flex-1 leading-snug">{label}</span>}
      {!collapsed && <NavStatusChip capability={item.capability} />}
    </Link>
  );
  return <li>{collapsed ? <Tooltip content={label} position="right" className="w-full">{link}</Tooltip> : link}</li>;
}

export default NavigationRail;
