'use client';

import React, { Suspense, useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { SolarCloseCircle as X, SolarExternalLink as ExternalLink } from '../ui/PremiumIcon';
import { getAppForPath, isNavItemActive } from '../../config/nav.config';
import { AppSwitcher, NavStatusChip, WithActiveSection, WorkspaceStatusCard, useNavGroups } from './navParts';
import BrandLogo from '../BrandLogo';
import { PremiumIcon } from '../ui/PremiumIcon';
import { BRAND } from '../../config/brand';

/**
 * Mobile Navigation Drawer
 * Accessible slide-in drawer with backdrop, focus trap, and Escape dismissal.
 */
export function MobileDrawer({ isOpen, onClose }) {
  const { t } = useTranslation();
  const pathname = usePathname() || '/';
  const drawerRef = useRef(null);
  const previousFocusRef = useRef(null);
  const [app, setApp] = useState(() => getAppForPath(pathname));

  // Close on Escape key and trap Tab focus inside open drawer
  useEffect(() => {
    if (!isOpen) {
      document.body.style.overflow = '';
      if (previousFocusRef.current && typeof previousFocusRef.current.focus === 'function') {
        previousFocusRef.current.focus();
        previousFocusRef.current = null;
      }
      return undefined;
    }

    previousFocusRef.current = document.activeElement;
    document.body.style.overflow = 'hidden';

    const focusTimer = setTimeout(() => {
      const firstFocusable = drawerRef.current?.querySelector(
        'button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])'
      );
      firstFocusable?.focus();
    }, 30);

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        onClose();
        return;
      }
      if (e.key === 'Tab' && drawerRef.current) {
        const focusable = drawerRef.current.querySelectorAll(
          'button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
        );
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => {
      clearTimeout(focusTimer);
      window.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = '';
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Mobile Navigation Menu"
      className="fixed inset-0 z-[9999] flex md:hidden bg-black/60 backdrop-blur-sm animate-fade-in"
      onClick={onClose}
    >
      <div
        ref={drawerRef}
        className="w-80 max-w-[85vw] bg-bg-surface h-full flex flex-col p-4 pt-[max(1rem,env(safe-area-inset-top,1rem))] pb-[max(1rem,env(safe-area-inset-bottom,1rem))] shadow-2xl border-r border-border-subtle animate-slide-in min-w-0"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between pb-4 mb-3 border-b border-border-subtle shrink-0">
          <Link href="/" onClick={onClose} aria-label={BRAND.homeLabel} className="flex items-center min-w-0 focus-ring-standard rounded-lg">
            <BrandLogo variant="auto" heightClass="h-8" />
          </Link>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close menu"
            className="p-2 rounded-lg min-w-[44px] min-h-[44px] flex items-center justify-center text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="pb-3 shrink-0">
          <AppSwitcher app={app} onChange={setApp} />
        </div>

        <Suspense fallback={<DrawerGroups app={app} pathname={pathname} sectionId={null} onClose={onClose} />}>
          <WithActiveSection>
            {(sectionId) => <DrawerGroups app={app} pathname={pathname} sectionId={sectionId} onClose={onClose} />}
          </WithActiveSection>
        </Suspense>

        {/* Drawer Footer */}
        <div className="pt-3 border-t border-border-subtle mt-2 flex items-end justify-between gap-3 text-xs text-fg-muted shrink-0">
          <WorkspaceStatusCard />
          <Link
            href="/"
            onClick={onClose}
            className="hover:text-accent flex items-center gap-1 font-mono transition-colors min-h-[44px] shrink-0"
          >
            {t('nav.exitToSite', 'Public site')} <ExternalLink className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>,
    document.body
  );
}

function DrawerGroups({ app, pathname, sectionId, onClose }) {
  const { t } = useTranslation();
  const groups = useNavGroups(app);
  return (
    <nav aria-label={t('nav.primary', 'Workspace sections')} className="flex-1 overflow-y-auto space-y-4 pr-1 scrollbar-thin">
      {groups.map((group) => (
        <div key={group.id} className="space-y-1">
          <h2 className="text-[11px] font-mono font-semibold uppercase text-fg-muted px-2 mb-1 tracking-wider">
            {t(group.titleKey, group.title)}
          </h2>
          {group.items.map((item) => {
            const label = t(item.labelKey, item.label);
            if (!item.route) {
              return (
                <div key={item.id} aria-disabled="true" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-fg-muted min-h-[44px]">
                  <PremiumIcon name={item.icon} className="w-4 h-4 shrink-0 opacity-60" />
                  <span className="truncate flex-1">{label}</span>
                  <NavStatusChip status={item.status} />
                </div>
              );
            }
            const isActive = isNavItemActive(item, pathname, sectionId);
            return (
              <Link
                key={item.id}
                href={item.route}
                onClick={onClose}
                aria-current={isActive ? 'page' : undefined}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium min-h-[44px] transition-colors focus-ring-standard ${
                  isActive ? 'bg-accent text-fg-inverse font-semibold shadow-sm' : 'text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated'
                }`}
              >
                <PremiumIcon name={item.icon} className="w-4 h-4 shrink-0" />
                <span className="truncate flex-1">{label}</span>
                <NavStatusChip status={item.status} isActive={isActive} />
              </Link>
            );
          })}
        </div>
      ))}
    </nav>
  );
}

export default MobileDrawer;
