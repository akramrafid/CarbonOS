'use client';

import React, { Suspense, memo, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import {
  SolarChevronLeft as ChevronLeft,
  SolarChevronRight as ChevronRight,
  SolarChevronDown as ChevronDown,
  SolarExternalLink as ExternalLink,
} from '../ui/PremiumIcon';
import { getAppForPath, isNavItemActive } from '../../config/nav.config';
import BrandLogo from '../BrandLogo';
import { Tooltip } from '../ui/Tooltip';
import { LayoutGroup, m } from 'framer-motion';
import { getSharedElementLayoutId, EASINGS, getPrefersReducedMotion } from '../../lib/motion';
import { PremiumIcon } from '../ui/PremiumIcon';
import { BRAND } from '../../config/brand';
import { AppSwitcher, NavStatusChip, WithActiveSection, WorkspaceStatusCard, useNavGroups } from './navParts';

/**
 * Persistent workspace sidebar:
 * - expanded (w-64) with grouped, collapsible sections and availability chips
 * - icon rail (w-16) with portaled tooltips
 * - CarbonOS / Field application switcher
 * - items the signed-in role cannot open are hidden (the API still enforces access)
 * - active item follows the route and the workspace `?section=`, and scrolls into view
 */
export const DashboardSidebar = memo(function DashboardSidebar({ collapsed, onToggleCollapse }) {
  const pathname = usePathname() || '/';
  const { t } = useTranslation();
  const routeApp = getAppForPath(pathname);
  // The switcher choice applies to the page it was made on; navigating resets it to the route's app.
  const [choice, setChoice] = useState({ path: pathname, app: routeApp });
  const app = choice.path === pathname ? choice.app : routeApp;

  return (
    <aside
      aria-label="Dashboard navigation"
      className={`hidden md:flex flex-col border-r border-border-subtle bg-bg-surface transition-[width] duration-200 select-none shrink-0 sticky top-0 h-screen z-40 min-w-0 ${collapsed ? 'w-16' : 'w-64'}`}
    >
      <div className={`h-16 flex items-center border-b border-border-subtle shrink-0 ${collapsed ? 'justify-center px-1.5 gap-1' : 'justify-between px-4'}`}>
        {!collapsed ? (
          <Link href="/" aria-label={BRAND.homeLabel} className="flex items-center min-w-0 focus-ring-standard rounded-lg">
            <BrandLogo variant="auto" heightClass="h-8" loading="lazy" />
          </Link>
        ) : (
          <Tooltip content={BRAND.homeLabel} position="right">
            <Link href="/" className="shrink-0 focus-ring-standard rounded-lg" aria-label={BRAND.homeLabel}>
              <BrandLogo variant="mark" heightClass="h-7" loading="lazy" />
            </Link>
          </Tooltip>
        )}
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label={collapsed ? t('nav.expandSidebar', 'Expand sidebar (Ctrl+B)') : t('nav.collapseSidebar', 'Collapse sidebar (Ctrl+B)')}
          className={`flex items-center justify-center rounded-lg text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated transition-colors focus-ring-standard ${collapsed ? 'min-w-[26px] min-h-[36px] p-1' : 'min-w-[44px] min-h-[44px] p-1.5'}`}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {!collapsed && (
        <div className="px-3 pt-3 pb-1 shrink-0">
          <AppSwitcher app={app} onChange={(next) => setChoice({ path: pathname, app: next })} />
        </div>
      )}

      <Suspense fallback={<SidebarGroups app={app} collapsed={collapsed} pathname={pathname} sectionId={null} />}>
        <WithActiveSection>
          {(sectionId) => <SidebarGroups app={app} collapsed={collapsed} pathname={pathname} sectionId={sectionId} />}
        </WithActiveSection>
      </Suspense>

      <div className={`border-t border-border-subtle shrink-0 ${collapsed ? 'p-2 flex justify-center' : 'p-3 flex items-end justify-between gap-2'}`}>
        {!collapsed && <WorkspaceStatusCard />}
        <Tooltip content={t('nav.exitToSite', 'Public site')} position={collapsed ? 'right' : 'top'}>
          <Link
            href="/"
            className="p-2 rounded-lg text-fg-muted hover:text-accent hover:bg-bg-elevated transition-colors focus-ring-standard shrink-0"
            aria-label={t('nav.exitToSite', 'Public site')}
          >
            <ExternalLink className="w-4 h-4" />
          </Link>
        </Tooltip>
      </div>
    </aside>
  );
});

function SidebarGroups({ app, collapsed, pathname, sectionId }) {
  const { t } = useTranslation();
  const groups = useNavGroups(app);
  const activeLinkRef = useRef(null);
  const [openGroups, setOpenGroups] = useState({});

  useEffect(() => {
    activeLinkRef.current?.scrollIntoView({ block: 'nearest', behavior: getPrefersReducedMotion() ? 'auto' : 'smooth' });
  }, [pathname, sectionId, collapsed]);

  return (
    <nav
      aria-label={t('nav.primary', 'Workspace sections')}
      className="flex-1 overflow-y-auto p-3 space-y-5 scrollbar-thin [mask-image:linear-gradient(to_bottom,transparent,black_12px,black_calc(100%-12px),transparent)] min-w-0"
    >
      <LayoutGroup id="dashboard-sidebar">
        {groups.map((group) => {
          const hasActive = group.items.some((item) => isNavItemActive(item, pathname, sectionId));
          const isOpen = collapsed || hasActive || (openGroups[group.id] ?? !group.collapsedByDefault);
          const title = t(group.titleKey, group.title);
          return (
            <div key={group.id} className="space-y-0.5">
              {collapsed ? (
                <div className="mx-2 my-2 border-t border-border-subtle" aria-hidden="true" />
              ) : (
                <button
                  type="button"
                  onClick={() => setOpenGroups((prev) => ({ ...prev, [group.id]: !isOpen }))}
                  className="w-full flex items-center justify-between px-2 py-1.5 min-h-[36px] text-[11px] font-mono font-semibold uppercase tracking-wider text-fg-muted hover:text-fg-primary transition-colors rounded focus-ring-standard"
                  aria-expanded={isOpen}
                >
                  <span className="truncate">{title}</span>
                  <ChevronDown className={`w-3.5 h-3.5 text-fg-muted/70 transition-transform duration-200 shrink-0 ${isOpen ? 'rotate-0' : '-rotate-90'}`} />
                </button>
              )}
              {isOpen && group.items.map((item) => (
                <SidebarItem
                  key={item.id}
                  item={item}
                  collapsed={collapsed}
                  isActive={isNavItemActive(item, pathname, sectionId)}
                  activeRef={activeLinkRef}
                />
              ))}
            </div>
          );
        })}
      </LayoutGroup>
    </nav>
  );
}

function SidebarItem({ item, collapsed, isActive, activeRef }) {
  const { t } = useTranslation();
  const label = t(item.labelKey, item.label);

  if (!item.route) {
    // Planned: listed so the roadmap is visible, but not a link and not focusable.
    if (collapsed) return null;
    return (
      <div className="flex items-center gap-3 px-3 py-2 rounded-xl text-sm text-fg-muted min-h-[40px]" aria-disabled="true">
        <PremiumIcon name={item.icon} className="w-4 h-4 shrink-0 opacity-60" />
        <span className="truncate flex-1">{label}</span>
        <NavStatusChip status={item.status} />
      </div>
    );
  }

  // The rail shows only an icon, so there the label must be the link's accessible name (the tooltip is visual only).
  const link = (
    <Link
      href={item.route}
      ref={isActive ? activeRef : undefined}
      aria-current={isActive ? 'page' : undefined}
      aria-label={collapsed ? label : undefined}
      className={`group relative flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-colors duration-150 min-h-[40px] focus-ring-standard min-w-0 ${
        isActive ? 'text-fg-inverse font-semibold' : 'text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated'
      } ${collapsed ? 'justify-center px-0' : ''}`}
    >
      {isActive && (
        <m.span
          layoutId={getSharedElementLayoutId('sidebar', 'active-pill')}
          transition={EASINGS.spring}
          className="absolute inset-0 rounded-xl bg-accent shadow-sm -z-0"
          aria-hidden="true"
        />
      )}
      <PremiumIcon name={item.icon} className="relative z-10 w-4 h-4 shrink-0 transition-transform group-hover:scale-105" />
      {!collapsed && <span className="relative z-10 truncate flex-1 text-left">{label}</span>}
      {!collapsed && <span className="relative z-10 ml-auto flex"><NavStatusChip status={item.status} isActive={isActive} /></span>}
    </Link>
  );

  if (!collapsed) return link;
  const statusSuffix = item.status && item.status !== 'available' ? ` (${item.status})` : '';
  return (
    <Tooltip content={`${label}${statusSuffix}`} position="right">
      {link}
    </Tooltip>
  );
}

export default DashboardSidebar;
