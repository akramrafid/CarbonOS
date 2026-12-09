'use client';

import React, { useState, useEffect, useCallback, useRef } from 'react';
import Link from 'next/link';
import { useRouter, usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import {
  SolarLogin as LogIn,
  SolarSun as Sun,
  SolarMoon as Moon,
  SolarArrowUpRight as ArrowUpRight,
  SolarMenu as Menu,
  SolarCloseCircle as X,
} from './ui/PremiumIcon';
import { useTheme } from '../context/ThemeContext';
import { getPrefersReducedMotion } from '../lib/motion';
import BrandLogo from './BrandLogo';

// Homepage sections are hash links (they resolve from any page via /#id); everything else is a real route.
const PRIMARY_NAV_LINKS = [
  { id: 'Platform', key: 'platform', isHash: true, hash: 'platform' },
  { id: 'Demo', key: 'demo', isHash: true, hash: 'demo' },
  { id: 'Solutions', key: 'solutions', path: '/solutions' },
  { id: 'Methodology', key: 'methodology', isHash: true, hash: 'methodology' },
  { id: 'Trust', key: 'trust', path: '/company/trust' },
];

const DRAWER_SECONDARY_LINKS = [
  { id: 'ESG Bill Intake', key: 'esgIntake', path: '/platform/esg' },
  { id: 'Climate Atlas', key: 'biomassHeatmap', path: '/carbon-monitoring' },
  { id: 'Carbon Registry', key: 'carbonRegistry', path: '/platform/carbon-registry' },
  { id: 'Farmers AI', key: 'farmersAi', path: '/farmers-ai' },
  { id: 'How It Works', key: 'howItWorks', path: '/how-it-works' },
  { id: 'Technology', key: 'technology', path: '/technology' },
];

const Navbar = () => {
  const [scrolled, setScrolled] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const mobileDrawerRef = useRef(null);
  const mobileToggleRef = useRef(null);
  const { t, i18n } = useTranslation();
  const { theme, toggleTheme } = useTheme();
  const router = useRouter();
  const pathname = usePathname() || '/';

  const toggleLanguage = () => {
    i18n.changeLanguage(i18n.language === 'en' ? 'bn' : 'en');
  };

  const closeMenu = useCallback(() => setIsMobileMenuOpen(false), []);

  // Lock body scroll + Escape & Tab focus trap when mobile drawer is open
  useEffect(() => {
    if (!isMobileMenuOpen) {
      document.body.style.overflow = '';
      return undefined;
    }

    document.body.style.overflow = 'hidden';

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setIsMobileMenuOpen(false);
        mobileToggleRef.current?.focus();
        return;
      }
      if (e.key === 'Tab' && mobileDrawerRef.current) {
        const focusable = mobileDrawerRef.current.querySelectorAll(
          'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'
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

    const focusTimer = setTimeout(() => {
      const firstLink = mobileDrawerRef.current?.querySelector('button:not([disabled]), a[href]');
      firstLink?.focus();
    }, 50);

    window.addEventListener('keydown', handleKeyDown);
    return () => {
      clearTimeout(focusTimer);
      window.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = '';
    };
  }, [isMobileMenuOpen]);

  const scrollToHash = useCallback((hash) => {
    const el = document.getElementById(hash);
    if (el) {
      el.scrollIntoView({ behavior: getPrefersReducedMotion() ? 'auto' : 'smooth', block: 'start' });
    }
  }, []);

  const handleHashClick = useCallback((e, hash) => {
    e.preventDefault();
    closeMenu();

    if (pathname === '/') {
      scrollToHash(hash);
    } else {
      router.push(`/#${hash}`);
    }
  }, [pathname, router, scrollToHash, closeMenu]);

  useEffect(() => {
    const onScroll = () => {
      setScrolled(window.scrollY > 12);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (pathname === '/' && window.location.hash) {
      const hash = window.location.hash.replace('#', '');
      setTimeout(() => scrollToHash(hash), 200);
    }
  }, [pathname, scrollToHash]);

  return (
    <>
      <header
        data-component="public-header"
        className={`sticky top-0 left-0 right-0 z-50 w-full border-b transition-colors duration-200 ${
          scrolled
            ? 'bg-bg-surface/95 border-border-strong backdrop-blur-md shadow-sm'
            : 'bg-bg-canvas/90 border-border-subtle backdrop-blur-md'
        }`}
      >
        <nav
          aria-label="Primary navigation"
          className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-2 sm:gap-4 px-3 sm:px-6 lg:px-8"
        >
          {/* Left: CarbonOS Brand Lockup */}
          <div className="flex items-center shrink-0">
            <Link
              href="/"
              aria-label="CarbonOS Home"
              className="flex items-center min-h-[44px] rounded-lg px-1 focus-ring-standard"
            >
              <BrandLogo variant="auto" heightClass="h-8" alt="CarbonZero" />
            </Link>
          </div>

          {/* Center: Clean Top-Level Enterprise Destinations */}
          <div className="hidden lg:flex items-center gap-1 min-w-0">
            {PRIMARY_NAV_LINKS.map((item) => {
              const isActive = item.path && pathname === item.path;
              const label = t(`nav.${item.key}`, item.id);

              if (item.path) {
                return (
                  <Link
                    key={item.id}
                    href={item.path}
                    aria-current={isActive ? 'page' : undefined}
                    className={`font-sans text-[13px] font-medium px-3 py-2 rounded-lg transition-colors whitespace-nowrap min-h-[40px] inline-flex items-center focus-ring-standard ${
                      isActive
                        ? 'bg-accent/15 text-accent font-semibold'
                        : 'text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated'
                    }`}
                  >
                    {label}
                  </Link>
                );
              }

              return (
                <a
                  key={item.id}
                  href={`/#${item.hash}`}
                  onClick={(e) => handleHashClick(e, item.hash)}
                  className="font-sans text-[13px] font-medium text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated px-3 py-2 rounded-lg transition-colors cursor-pointer whitespace-nowrap min-h-[40px] inline-flex items-center focus-ring-standard"
                >
                  {label}
                </a>
              );
            })}
          </div>

          {/* Right: Language, Theme, Sign In, Request Pilot & Mobile Trigger */}
          <div className="flex items-center justify-end gap-1 sm:gap-2 shrink-0">
            {/* Language Toggle */}
            <button
              type="button"
              onClick={toggleLanguage}
              title={`Current language is ${i18n.language === 'en' ? 'English' : 'Bengali'}. Click to switch language`}
              className="font-sans font-semibold text-xs px-2 sm:px-2.5 min-h-[44px] min-w-[44px] rounded-lg border border-border-subtle bg-bg-surface/60 hover:bg-bg-elevated text-fg-secondary hover:text-fg-primary flex items-center justify-center gap-1 transition-colors focus-ring-standard cursor-pointer"
            >
              <span className={i18n.language === 'en' ? 'text-fg-primary font-bold' : 'text-fg-muted'}>EN</span>
              <span aria-hidden="true" className="text-border-strong">/</span>
              <span className={i18n.language === 'bn' ? 'text-fg-primary font-bold' : 'text-fg-muted'}>বাংলা</span>
            </button>

            {/* Theme Toggle */}
            <button
              id="theme-toggle-btn"
              type="button"
              onClick={toggleTheme}
              className="min-w-[44px] min-h-[44px] rounded-lg border border-border-subtle bg-bg-surface/60 hover:bg-bg-elevated text-fg-secondary hover:text-fg-primary flex items-center justify-center transition-colors focus-ring-standard cursor-pointer"
              aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
              title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {theme === 'dark' ? (
                <Sun size={16} className="text-accent" aria-hidden="true" />
              ) : (
                <Moon size={16} className="text-fg-primary" aria-hidden="true" />
              )}
            </button>

            {/* Sign In Link */}
            <Link
              href="/platform/esg"
              className="hidden sm:inline-flex items-center gap-1.5 font-sans text-[13px] font-medium text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated px-3 rounded-lg transition-colors min-h-[44px] whitespace-nowrap focus-ring-standard"
            >
              <span>{t('nav.signIn', 'Sign In')}</span>
              <LogIn size={15} aria-hidden="true" />
            </Link>

            {/* Request a Pilot: a real page (/pilot), styled as a link so the route keeps a single primary button */}
            <Link
              href="/pilot"
              aria-current={pathname === '/pilot' ? 'page' : undefined}
              className="hidden xl:inline-flex items-center gap-1.5 font-sans text-[13px] font-semibold text-fg-inverse bg-accent hover:bg-accent-hover px-4 rounded-lg transition-colors whitespace-nowrap shrink-0 min-h-[40px] focus-ring-standard"
            >
              <span>{t('nav.requestPilot', 'Request a Pilot')}</span>
              <ArrowUpRight size={14} aria-hidden="true" />
            </Link>

            {/* Mobile Menu Toggle */}
            <button
              ref={mobileToggleRef}
              type="button"
              className="lg:hidden min-w-[44px] min-h-[44px] p-2 inline-flex items-center justify-center rounded-lg border border-border-subtle bg-bg-surface/60 text-fg-primary hover:bg-bg-elevated transition-colors focus-ring-standard cursor-pointer"
              onClick={() => setIsMobileMenuOpen((prev) => !prev)}
              aria-label={isMobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={isMobileMenuOpen}
              aria-controls="mobile-menu-drawer"
            >
              {isMobileMenuOpen ? <X size={18} aria-hidden="true" /> : <Menu size={18} aria-hidden="true" />}
            </button>
          </div>
        </nav>
      </header>

      {/* Mobile Navigation Drawer — Dual-Theme Semantic Tokens & Focus Trap */}
      {isMobileMenuOpen && (
        <div
          className="fixed inset-0 z-[60] lg:hidden bg-bg-canvas/75 backdrop-blur-sm"
          onClick={closeMenu}
          aria-hidden="false"
        >
          <div
            ref={mobileDrawerRef}
            id="mobile-menu-drawer"
            role="dialog"
            aria-modal="true"
            aria-label="Mobile navigation menu"
            onClick={(e) => e.stopPropagation()}
            className="fixed inset-y-0 right-0 w-full max-w-sm bg-bg-surface border-l border-border-subtle shadow-2xl flex flex-col overflow-y-auto pt-[max(1rem,env(safe-area-inset-top,1rem))] pb-[max(1.5rem,env(safe-area-inset-bottom,1.5rem))] px-5"
          >
            <div className="flex items-center justify-between pb-4 border-b border-border-subtle">
              <Link href="/" onClick={closeMenu} aria-label="CarbonOS Home" className="focus-ring-standard rounded-lg">
                <BrandLogo variant="auto" heightClass="h-8" alt="CarbonZero" />
              </Link>
              <button
                type="button"
                onClick={closeMenu}
                aria-label="Close navigation menu"
                className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded-lg text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated focus-ring-standard"
              >
                <X size={20} aria-hidden="true" />
              </button>
            </div>

            <div className="py-4 space-y-1">
              <p className="px-2 pb-1 text-[11px] font-mono font-semibold uppercase tracking-wider text-fg-muted">
                {t('nav.menuPrimary', 'Primary')}
              </p>
              {PRIMARY_NAV_LINKS.map((item) => {
                const isActive = item.path && pathname === item.path;
                const label = t(`nav.${item.key}`, item.id);
                if (item.path) {
                  return (
                    <Link
                      key={item.id}
                      href={item.path}
                      onClick={closeMenu}
                      aria-current={isActive ? 'page' : undefined}
                      className={`flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium min-h-[44px] transition-colors focus-ring-standard ${
                        isActive
                          ? 'bg-accent/15 text-accent font-semibold'
                          : 'text-fg-primary hover:bg-bg-elevated'
                      }`}
                    >
                      <span>{label}</span>
                    </Link>
                  );
                }
                return (
                  <a
                    key={item.id}
                    href={`/#${item.hash}`}
                    onClick={(e) => handleHashClick(e, item.hash)}
                    className="flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium text-fg-primary hover:bg-bg-elevated min-h-[44px] transition-colors focus-ring-standard"
                  >
                    <span>{label}</span>
                  </a>
                );
              })}
            </div>

            <div className="py-4 border-t border-border-subtle space-y-1">
              <p className="px-2 pb-1 text-[11px] font-mono font-semibold uppercase tracking-wider text-fg-muted">
                {t('nav.menuModules', 'Platform & Modules')}
              </p>
              {DRAWER_SECONDARY_LINKS.map((item) => {
                const isActive = pathname === item.path;
                return (
                  <Link
                    key={item.id}
                    href={item.path}
                    onClick={closeMenu}
                    aria-current={isActive ? 'page' : undefined}
                    className={`flex items-center justify-between px-3 py-2 rounded-xl text-sm min-h-[44px] transition-colors focus-ring-standard ${
                      isActive
                        ? 'bg-accent/15 text-accent font-semibold'
                        : 'text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated'
                    }`}
                  >
                    <span>{t(`nav.${item.key}`, item.id)}</span>
                  </Link>
                );
              })}
            </div>

            <div className="mt-auto pt-4 border-t border-border-subtle space-y-2.5">
              <Link
                href="/pilot"
                onClick={closeMenu}
                className="w-full bg-accent hover:bg-accent-hover text-fg-inverse font-sans font-semibold text-sm px-5 py-3 rounded-xl transition-colors flex items-center justify-center gap-2 min-h-[48px] focus-ring-standard"
              >
                <span>{t('nav.requestPilot', 'Request a Pilot')}</span>
                <ArrowUpRight size={16} aria-hidden="true" />
              </Link>

              <Link
                href="/platform/esg"
                onClick={closeMenu}
                className="w-full border border-border-strong bg-bg-muted hover:bg-bg-elevated text-fg-primary font-sans font-semibold text-sm px-5 py-3 rounded-xl flex items-center justify-center gap-2 transition-colors min-h-[48px] focus-ring-standard"
              >
                <span>{t('nav.signInWorkspace', 'Sign In to Workspace')}</span>
                <LogIn size={16} aria-hidden="true" />
              </Link>
            </div>
          </div>
        </div>
      )}

    </>
  );
};

export default Navbar;
