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
  SolarArrowRight as ArrowRight,
  SolarChevronDown as ChevronDown,
  SolarMenu as Menu,
  SolarCloseCircle as X,
  SolarBillCheck,
  SolarMapWave,
  SolarTable,
  SolarVerified,
  SolarChartSquare,
  SolarLeaf,
  SolarLayers,
  SolarCpu,
  SolarGlobe,
  SolarPulse,
  SolarFactory,
  SolarBook,
  SolarShieldCheck,
} from './ui/PremiumIcon';
import { useTheme } from '../context/ThemeContext';
import { getPrefersReducedMotion } from '../lib/motion';
import BrandLogo from './BrandLogo';
import './header.css';
import { BRAND } from '../config/brand';

// Homepage sections resolve cleanly from any route via /#id; pages are real Next.js routes.
const PRIMARY_NAV_LINKS = [
  { id: 'Platform', key: 'platform', isHash: true, hash: 'platform', hasMega: true, Icon: SolarGlobe },
  { id: 'Demo', key: 'demo', isHash: true, hash: 'demo', Icon: SolarPulse },
  { id: 'Solutions', key: 'solutions', path: '/solutions', Icon: SolarFactory },
  { id: 'Methodology', key: 'methodology', isHash: true, hash: 'methodology', Icon: SolarBook },
  { id: 'Trust', key: 'trust', path: '/company/trust', Icon: SolarShieldCheck },
];

const PLATFORM_CORE_MODULES = [
  {
    id: 'ESG Bill Intake',
    key: 'esgIntake',
    descKey: 'descEsgIntake',
    fallbackDesc: 'Extract utility bills with page-level evidence and human sign-off.',
    path: '/platform/esg',
    Icon: SolarBillCheck,
  },
  {
    id: 'GIS Biomass Heatmap',
    key: 'biomassHeatmap',
    descKey: 'descBiomassHeatmap',
    fallbackDesc: 'Copernicus Sentinel satellite dMRV and pixel biomass inspector.',
    path: '/carbon-monitoring',
    Icon: SolarMapWave,
  },
  {
    id: 'Carbon Ledger',
    key: 'carbonLedger',
    descKey: 'descCarbonLedger',
    fallbackDesc: 'Scope 1–3 emissions ledger with reproducible calculation formulas.',
    path: '/platform/carbon-registry',
    Icon: SolarTable,
  },
  {
    id: 'Audit & Verification',
    key: 'verification',
    descKey: 'descVerification',
    fallbackDesc: 'Approval separation, review logs, and assurance-ready evidence packs.',
    path: '/platform/verification-workflow',
    Icon: SolarVerified,
  },
];

const PLATFORM_SYSTEM_MODULES = [
  {
    id: 'SaaS Accounting',
    key: 'saasAccounting',
    descKey: 'descSaasAccounting',
    fallbackDesc: 'Facility-level inventory workspace and locked reporting periods.',
    path: '/platform/saas-dashboard',
    Icon: SolarChartSquare,
  },
  {
    id: 'Farmers AI',
    key: 'farmersAi',
    descKey: 'descFarmersAi',
    fallbackDesc: 'Field telemetry, crop diagnostics, and cooperative MFS payouts.',
    path: '/farmers-ai',
    Icon: SolarLeaf,
  },
  {
    id: 'How It Works',
    key: 'howItWorks',
    descKey: 'descHowItWorks',
    fallbackDesc: 'End-to-end walkthrough from raw utility invoice to final disclosure.',
    path: '/how-it-works',
    Icon: SolarLayers,
  },
  {
    id: 'Technology',
    key: 'technology',
    descKey: 'descTechnology',
    fallbackDesc: 'Exact decimal engine, SHA-256 document hashing, and MRV stack.',
    path: '/technology',
    Icon: SolarCpu,
  },
];

const DRAWER_MODULES = [...PLATFORM_CORE_MODULES, ...PLATFORM_SYSTEM_MODULES];

const Navbar = () => {
  const [scrolled, setScrolled] = useState(false);
  const [activeSection, setActiveSection] = useState(null);
  const [platformOpenPath, setPlatformOpenPath] = useState(null);
  const [mobileMenuOpenPath, setMobileMenuOpenPath] = useState(null);

  const headerRef = useRef(null);
  const progressBarRef = useRef(null);
  const platformTriggerRef = useRef(null);
  const platformHoverTimerRef = useRef(null);
  const platformHoverOpenedAtRef = useRef(0);
  const mobileDrawerRef = useRef(null);
  const mobileToggleRef = useRef(null);

  const { t, i18n } = useTranslation();
  const { theme, toggleTheme } = useTheme();
  const router = useRouter();
  const pathname = usePathname() || '/';

  const isPlatformOpen = platformOpenPath === pathname;
  const isMobileMenuOpen = mobileMenuOpenPath === pathname;
  const currentSection = pathname === '/' ? activeSection : null;

  const isEn = i18n.language !== 'bn';

  const toggleLanguage = () => {
    i18n.changeLanguage(isEn ? 'bn' : 'en');
  };

  const closeMenu = useCallback(() => setMobileMenuOpenPath(null), []);
  const closePlatform = useCallback(() => {
    if (platformHoverTimerRef.current) {
      clearTimeout(platformHoverTimerRef.current);
      platformHoverTimerRef.current = null;
    }
    setPlatformOpenPath(null);
  }, []);

  // Clear pending hover timer on unmount
  useEffect(() => {
    return () => {
      if (platformHoverTimerRef.current) clearTimeout(platformHoverTimerRef.current);
    };
  }, []);

  const canHoverPointer = () =>
    typeof window !== 'undefined' &&
    window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  const handlePlatformMouseEnter = () => {
    if (!canHoverPointer()) return;
    if (platformHoverTimerRef.current) {
      clearTimeout(platformHoverTimerRef.current);
      platformHoverTimerRef.current = null;
    }
    if (!isPlatformOpen) {
      platformHoverOpenedAtRef.current = Date.now();
    }
    setPlatformOpenPath(pathname);
  };

  const handlePlatformMouseLeave = () => {
    if (!canHoverPointer()) return;
    platformHoverTimerRef.current = setTimeout(() => {
      setPlatformOpenPath(null);
    }, 150);
  };

  const handlePlatformClick = (e) => {
    const isKeyboardClick = e.detail === 0;
    const justOpenedByHover = !isKeyboardClick && Date.now() - platformHoverOpenedAtRef.current < 400;
    setPlatformOpenPath((prev) => {
      if (prev === pathname) {
        return justOpenedByHover ? pathname : null;
      }
      return pathname;
    });
  };

  // Dismiss Platform mega-popover on Escape or outside click
  useEffect(() => {
    if (!isPlatformOpen) return undefined;

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setPlatformOpenPath(null);
        platformTriggerRef.current?.focus();
      }
    };

    const handlePointerDown = (e) => {
      if (headerRef.current && !headerRef.current.contains(e.target)) {
        setPlatformOpenPath(null);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    document.addEventListener('pointerdown', handlePointerDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('pointerdown', handlePointerDown);
    };
  }, [isPlatformOpen]);

  // Lock body scroll + Escape & Tab focus trap when mobile drawer is open
  useEffect(() => {
    if (!isMobileMenuOpen) {
      document.body.style.overflow = '';
      return undefined;
    }

    document.body.style.overflow = 'hidden';

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setMobileMenuOpenPath(null);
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
      const firstFocusable = mobileDrawerRef.current?.querySelector('button:not([disabled]), a[href]');
      firstFocusable?.focus();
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

  const handleHashClick = useCallback(
    (e, hash) => {
      e.preventDefault();
      closeMenu();
      closePlatform();

      if (pathname === '/') {
        scrollToHash(hash);
      } else {
        router.push(`/#${hash}`);
      }
    },
    [pathname, router, scrollToHash, closeMenu, closePlatform]
  );

  // Passive scroll listener: toggle elevated state at 16px + GPU scaleX progress bar with zero React re-renders
  useEffect(() => {
    let rafId = null;

    const updateScroll = () => {
      rafId = null;
      const y = window.scrollY;
      setScrolled((prev) => {
        const next = y > 16;
        return prev === next ? prev : next;
      });
      if (y < 260) {
        setActiveSection((prev) => (prev === null ? prev : null));
      }
      if (progressBarRef.current) {
        const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
        const ratio = maxScroll > 0 ? Math.min(1, Math.max(0, y / maxScroll)) : 0;
        progressBarRef.current.style.transform = `scaleX(${ratio.toFixed(4)})`;
      }
    };

    const onScroll = () => {
      if (rafId === null) {
        rafId = window.requestAnimationFrame(updateScroll);
      }
    };

    updateScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll, { passive: true });
    return () => {
      if (rafId !== null) window.cancelAnimationFrame(rafId);
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
    };
  }, [pathname]);

  // Observe homepage sections so the center pill rail tracks reading location cleanly
  useEffect(() => {
    if (pathname !== '/' || typeof IntersectionObserver === 'undefined') {
      return undefined;
    }

    const sectionIds = ['demo', 'platform', 'methodology'];
    const elements = sectionIds
      .map((id) => document.getElementById(id))
      .filter(Boolean);

    if (elements.length === 0) return undefined;

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio);
        if (visible.length > 0 && window.scrollY >= 260) {
          setActiveSection(visible[0].target.id);
        }
      },
      { rootMargin: '-22% 0px -55% 0px', threshold: [0.05, 0.25, 0.5] }
    );

    elements.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, [pathname]);

  // Smooth jump when navigating onto /#hash from another route
  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (pathname === '/' && window.location.hash) {
      const hash = window.location.hash.replace('#', '');
      setTimeout(() => scrollToHash(hash), 200);
    }
  }, [pathname, scrollToHash]);

  const isPlatformRouteActive =
    pathname === '/how-it-works' || pathname === '/technology';

  return (
    <>
      <header
        ref={headerRef}
        data-component="public-header"
        data-scrolled={scrolled ? 'true' : 'false'}
        className={`sticky top-0 left-0 right-0 z-50 w-full cos-header-shell ${
          scrolled ? 'cos-header-shell--scrolled' : ''
        }`}
      >
        <nav
          data-floating-nav="true"
          aria-label="Primary navigation"
          className="relative mx-auto flex h-16 lg:h-[72px] w-full max-w-7xl items-center justify-between gap-2 xl:gap-4 px-3 sm:px-6 lg:px-8"
        >
          {/* Left: Official CarbonZero Brand Lockup */}
          <div className="flex items-center shrink-0">
            <Link
              href="/"
              aria-label={BRAND.homeLabel}
              onClick={closePlatform}
              className="flex items-center min-h-[44px] rounded-xl px-1 transition-opacity duration-150 hover:opacity-90 focus-ring-standard"
            >
              <BrandLogo variant="auto" heightClass="h-8" />
            </Link>
          </div>

          {/* Center: Recessed Precision Pill Navigation Rail */}
          <div
            className="hidden lg:flex items-center h-11 rounded-full p-1 gap-0.5 min-w-0 cos-nav-rail"
            onMouseLeave={handlePlatformMouseLeave}
          >
            {PRIMARY_NAV_LINKS.map((item) => {
              const label = t(`nav.${item.key}`, item.id);
              const isRouteActive = Boolean(item.path && pathname === item.path);
              const isSectionActive = Boolean(item.hash && currentSection === item.hash);
              const isLocationActive = item.hasMega
                ? (isSectionActive || isPlatformRouteActive)
                : (isRouteActive || isSectionActive);
              const isHighlighted = item.hasMega ? (isPlatformOpen || isLocationActive) : isLocationActive;

              const basePillClass =
                'relative inline-flex items-center gap-1.5 rounded-full border font-sans text-[13px] px-3 xl:px-3.5 min-h-[36px] whitespace-nowrap cursor-pointer transition-[color,background-color,border-color,box-shadow,transform] duration-150 active:scale-[0.98] focus-ring-standard';
              const statePillClass = isLocationActive
                ? 'cos-nav-pill-active font-semibold'
                : isHighlighted
                  ? 'bg-bg-surface/85 text-fg-primary border-border-subtle font-semibold'
                  : 'border-transparent font-medium text-fg-secondary hover:text-fg-primary hover:bg-bg-surface/65';

              if (item.hasMega) {
                return (
                  <button
                    key={item.id}
                    ref={platformTriggerRef}
                    type="button"
                    aria-expanded={isPlatformOpen}
                    aria-haspopup="true"
                    aria-controls="platform-mega-menu"
                    onMouseEnter={handlePlatformMouseEnter}
                    onClick={handlePlatformClick}
                    className={`${basePillClass} ${statePillClass}`}
                  >
                    {isLocationActive && (
                      <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-accent shrink-0" />
                    )}
                    <span>{label}</span>
                    <ChevronDown
                      size={14}
                      aria-hidden="true"
                      className={`text-fg-muted transition-transform duration-200 ${
                        isPlatformOpen ? 'rotate-180 text-fg-accent' : ''
                      }`}
                    />
                  </button>
                );
              }

              if (item.path) {
                return (
                  <Link
                    key={item.id}
                    href={item.path}
                    onMouseEnter={closePlatform}
                    aria-current={isRouteActive ? 'page' : undefined}
                    className={`${basePillClass} ${statePillClass}`}
                  >
                    {isLocationActive && (
                      <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-accent shrink-0" />
                    )}
                    <span>{label}</span>
                  </Link>
                );
              }

              return (
                <a
                  key={item.id}
                  href={`/#${item.hash}`}
                  onMouseEnter={closePlatform}
                  onClick={(e) => handleHashClick(e, item.hash)}
                  className={`${basePillClass} ${statePillClass}`}
                >
                  {isLocationActive && (
                    <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-accent shrink-0" />
                  )}
                  <span>{label}</span>
                </a>
              );
            })}
          </div>

          {/* Right: Unified Utility Capsule, Sign In, Flagship CTA & Mobile Trigger */}
          <div className="flex items-center justify-end gap-1.5 xl:gap-2.5 shrink-0">
            {/* Segmented Utility Dock (Language + Theme, matched 44px rail) */}
            <div className="flex items-center h-11 rounded-full cos-nav-rail">
              <button
                type="button"
                onClick={toggleLanguage}
                title={`Current language is ${isEn ? 'English' : 'Bengali'}. Click to switch language`}
                className="font-sans text-xs min-h-[44px] min-w-[44px] pl-1.5 pr-2 rounded-full text-fg-secondary hover:text-fg-primary flex items-center justify-center gap-1 transition-[color,background-color,transform] duration-150 active:scale-[0.97] focus-ring-standard cursor-pointer"
              >
                <span
                  className={`px-1.5 py-0.5 rounded-full leading-none transition-colors duration-150 ${
                    isEn ? 'cos-lang-active font-bold' : 'text-fg-muted font-medium'
                  }`}
                >
                  EN
                </span>
                <span
                  className={`px-1.5 py-0.5 rounded-full leading-none transition-colors duration-150 ${
                    !isEn ? 'cos-lang-active font-bold' : 'text-fg-muted font-medium'
                  }`}
                >
                  বাংলা
                </span>
              </button>

              <span aria-hidden="true" className="h-4 w-px bg-border-subtle shrink-0" />

              <button
                id="theme-toggle-btn"
                type="button"
                onClick={toggleTheme}
                className="cos-theme-btn min-w-[44px] min-h-[44px] rounded-full hover:bg-bg-elevated/80 text-fg-secondary hover:text-fg-primary flex items-center justify-center transition-[color,background-color,transform] duration-150 active:scale-[0.95] focus-ring-standard cursor-pointer"
                aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
                title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
              >
                {theme === 'dark' ? (
                  <Sun size={17} className="cos-theme-icon text-accent" aria-hidden="true" />
                ) : (
                  <Moon size={17} className="cos-theme-icon text-fg-primary" aria-hidden="true" />
                )}
              </button>
            </div>

            <span aria-hidden="true" className="hidden sm:block h-5 w-px bg-border-subtle shrink-0" />

            {/* Sign In Ghost Pill */}
            <Link
              href="/platform/esg"
              onClick={closePlatform}
              className="hidden sm:inline-flex lg:hidden xl:inline-flex items-center gap-1.5 font-sans text-[13px] font-medium text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated px-3 rounded-full transition-[color,background-color,transform] duration-150 active:scale-[0.98] min-h-[44px] whitespace-nowrap focus-ring-standard"
            >
              <span>{t('nav.signIn', 'Sign In')}</span>
              <LogIn size={15} aria-hidden="true" />
            </Link>

            {/* Flagship Request a Pilot CTA Pill (link semantics to preserve single primary button per route) */}
            <Link
              href="/pilot"
              onClick={closePlatform}
              aria-current={pathname === '/pilot' ? 'page' : undefined}
              className="hidden lg:inline-flex items-center gap-1.5 font-sans text-[13px] font-semibold text-fg-inverse bg-accent hover:bg-accent-hover px-4 xl:px-5 rounded-full whitespace-nowrap shrink-0 h-11 min-h-[44px] active:scale-[0.97] cos-header-cta focus-ring-standard"
            >
              <span>{t('nav.requestPilot', 'Request a Pilot')}</span>
              <ArrowUpRight size={15} aria-hidden="true" className="cos-header-cta-arrow" />
            </Link>

            {/* Mobile Menu Trigger */}
            <button
              ref={mobileToggleRef}
              type="button"
              className="lg:hidden min-w-[44px] min-h-[44px] p-2 inline-flex items-center justify-center rounded-full border border-border-subtle bg-bg-muted/80 text-fg-primary hover:bg-bg-elevated transition-[background-color,transform] duration-150 active:scale-[0.96] focus-ring-standard cursor-pointer"
              onClick={() => setMobileMenuOpenPath((prev) => (prev === pathname ? null : pathname))}
              aria-label={isMobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={isMobileMenuOpen}
              aria-controls="mobile-menu-drawer"
            >
              {isMobileMenuOpen ? <X size={19} aria-hidden="true" /> : <Menu size={19} aria-hidden="true" />}
            </button>
          </div>

          {/* Desktop Architectural Platform Mega-Popover */}
          {isPlatformOpen && (
            <div
              id="platform-mega-menu"
              onMouseEnter={handlePlatformMouseEnter}
              onMouseLeave={handlePlatformMouseLeave}
              className="hidden lg:block absolute left-1/2 top-full -translate-x-1/2 pt-2.5 z-50"
            >
              <div className="cos-mega-panel cos-mega-enter w-[min(46rem,calc(100vw-2rem))] rounded-2xl overflow-hidden">
                {/* Top Architecture Strip */}
                <div className="flex items-center justify-between border-b border-border-subtle px-5 py-3 bg-bg-muted/45">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">
                    {t('nav.architectureLabel', 'CarbonOS Platform')}
                  </span>
                  <Link
                    href="/#platform"
                    onClick={(e) => handleHashClick(e, 'platform')}
                    className="group inline-flex items-center gap-1.5 font-sans text-xs font-semibold text-fg-accent hover:underline focus-ring-standard rounded px-1 py-0.5"
                  >
                    <span>{t('nav.platformOverview', 'Platform overview')}</span>
                    <ArrowRight
                      size={14}
                      aria-hidden="true"
                      className="transition-transform duration-150 group-hover:translate-x-0.5"
                    />
                  </Link>
                </div>

                {/* Two-Column Module Grid */}
                <div className="grid grid-cols-2 gap-x-5 gap-y-2 p-4">
                  {/* Column 1: Core Accounting & MRV */}
                  <div className="space-y-1">
                    <p className="px-2.5 pb-1 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-fg-muted">
                      {t('nav.coreWorkspace', 'Core Accounting & MRV')}
                    </p>
                    {PLATFORM_CORE_MODULES.map((item) => {
                      const ModuleIcon = item.Icon;
                      const isCurrent = pathname === item.path;
                      return (
                        <Link
                          key={item.path}
                          href={item.path}
                          onClick={closePlatform}
                          aria-current={isCurrent ? 'page' : undefined}
                          className={`group flex items-start gap-3 rounded-xl p-2.5 transition-[background-color,border-color,transform] duration-150 active:scale-[0.99] focus-ring-standard ${
                            isCurrent ? 'bg-accent/10' : 'hover:bg-bg-elevated'
                          }`}
                        >
                          <span
                            className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border transition-[background-color,border-color,color] duration-150 ${
                              isCurrent
                                ? 'border-accent/40 bg-accent/15 text-fg-accent'
                                : 'border-border-subtle bg-bg-muted/80 text-fg-accent group-hover:border-accent/40 group-hover:bg-accent/10'
                            }`}
                          >
                            <ModuleIcon size={18} aria-hidden="true" />
                          </span>
                          <span className="min-w-0 flex-1">
                            <span className="flex items-center justify-between gap-2">
                              <span className="font-sans text-[13px] font-semibold text-fg-primary group-hover:text-fg-accent transition-colors duration-150 truncate">
                                {t(`nav.${item.key}`, item.id)}
                              </span>
                              <ArrowRight
                                size={13}
                                aria-hidden="true"
                                className="shrink-0 text-fg-muted opacity-0 -translate-x-1 transition-[opacity,transform] duration-150 group-hover:opacity-100 group-hover:translate-x-0"
                              />
                            </span>
                            <span className="mt-0.5 block font-sans text-xs leading-snug text-fg-muted line-clamp-2">
                              {t(`nav.${item.descKey}`, item.fallbackDesc)}
                            </span>
                          </span>
                        </Link>
                      );
                    })}
                  </div>

                  {/* Column 2: Field & Architecture */}
                  <div className="space-y-1 border-l border-border-subtle pl-5">
                    <p className="px-2.5 pb-1 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-fg-muted">
                      {t('nav.fieldAndSystem', 'Field & Architecture')}
                    </p>
                    {PLATFORM_SYSTEM_MODULES.map((item) => {
                      const ModuleIcon = item.Icon;
                      const isCurrent = pathname === item.path;
                      return (
                        <Link
                          key={item.path}
                          href={item.path}
                          onClick={closePlatform}
                          aria-current={isCurrent ? 'page' : undefined}
                          className={`group flex items-start gap-3 rounded-xl p-2.5 transition-[background-color,border-color,transform] duration-150 active:scale-[0.99] focus-ring-standard ${
                            isCurrent ? 'bg-accent/10' : 'hover:bg-bg-elevated'
                          }`}
                        >
                          <span
                            className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border transition-[background-color,border-color,color] duration-150 ${
                              isCurrent
                                ? 'border-accent/40 bg-accent/15 text-fg-accent'
                                : 'border-border-subtle bg-bg-muted/80 text-secondary-accent group-hover:border-accent/40 group-hover:bg-accent/10 group-hover:text-fg-accent'
                            }`}
                          >
                            <ModuleIcon size={18} aria-hidden="true" />
                          </span>
                          <span className="min-w-0 flex-1">
                            <span className="flex items-center justify-between gap-2">
                              <span className="font-sans text-[13px] font-semibold text-fg-primary group-hover:text-fg-accent transition-colors duration-150 truncate">
                                {t(`nav.${item.key}`, item.id)}
                              </span>
                              <ArrowRight
                                size={13}
                                aria-hidden="true"
                                className="shrink-0 text-fg-muted opacity-0 -translate-x-1 transition-[opacity,transform] duration-150 group-hover:opacity-100 group-hover:translate-x-0"
                              />
                            </span>
                            <span className="mt-0.5 block font-sans text-xs leading-snug text-fg-muted line-clamp-2">
                              {t(`nav.${item.descKey}`, item.fallbackDesc)}
                            </span>
                          </span>
                        </Link>
                      );
                    })}
                  </div>
                </div>

                {/* Quiet Honest Architecture Footer */}
                <div className="flex items-center justify-between gap-4 border-t border-border-subtle bg-bg-muted/65 px-5 py-3">
                  <div className="flex items-center gap-2 min-w-0 text-xs text-fg-secondary">
                    <SolarShieldCheck size={16} aria-hidden="true" className="shrink-0 text-fg-accent" />
                    <span className="truncate font-sans">
                      {t('nav.trustStrip', 'Deterministic decimal math · Human-reviewed evidence · Traceable provenance')}
                    </span>
                  </div>
                  <Link
                    href="/solutions"
                    onClick={closePlatform}
                    className="group shrink-0 inline-flex items-center gap-1 font-sans text-xs font-semibold text-fg-primary hover:text-fg-accent transition-colors duration-150 focus-ring-standard rounded px-1 py-0.5"
                  >
                    <span>{t('nav.industrySolutions', 'Industry solutions')}</span>
                    <ArrowUpRight
                      size={14}
                      aria-hidden="true"
                      className="transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                    />
                  </Link>
                </div>
              </div>
            </div>
          )}
        </nav>

        {/* Precision GPU-accelerated scroll progress hairline */}
        <div
          ref={progressBarRef}
          aria-hidden="true"
          className="cos-header-progress"
        />
      </header>

      {/* Mobile & Tablet Architectural Drawer — Dual-Theme Semantic Tokens & Strict Focus Trap */}
      {isMobileMenuOpen && (
        <div
          className="cos-drawer-scrim fixed inset-0 z-[60] lg:hidden bg-bg-canvas/75 backdrop-blur-md"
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
            className="cos-drawer-sheet fixed inset-y-0 right-0 w-full max-w-sm bg-bg-surface border-l border-border-subtle shadow-2xl flex flex-col overflow-y-auto pt-[max(1rem,env(safe-area-inset-top,1rem))] pb-[max(1.5rem,env(safe-area-inset-bottom,1.5rem))] px-5"
          >
            {/* Drawer Header */}
            <div className="flex items-center justify-between pb-4 border-b border-border-subtle">
              <Link
                href="/"
                onClick={closeMenu}
                aria-label={BRAND.homeLabel}
                className="focus-ring-standard rounded-xl"
              >
                <BrandLogo variant="auto" heightClass="h-8" />
              </Link>
              <button
                type="button"
                onClick={closeMenu}
                aria-label="Close navigation menu"
                className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded-full border border-border-subtle bg-bg-muted/70 text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated active:scale-[0.96] transition-[color,background-color,transform] duration-150 focus-ring-standard"
              >
                <X size={20} aria-hidden="true" />
              </button>
            </div>

            {/* Primary Links */}
            <div className="py-4 space-y-1">
              <p className="px-2 pb-1.5 text-[11px] font-mono font-semibold uppercase tracking-[0.14em] text-fg-muted">
                {t('nav.menuPrimary', 'Primary')}
              </p>
              {PRIMARY_NAV_LINKS.map((item) => {
                const NavIcon = item.Icon;
                const isActive = Boolean(item.path && pathname === item.path);
                const label = t(`nav.${item.key}`, item.id);
                const rowClass = `flex items-center justify-between gap-3 px-3 py-2.5 rounded-xl text-sm font-medium min-h-[44px] transition-[background-color,color,transform] duration-150 active:scale-[0.99] focus-ring-standard ${
                  isActive
                    ? 'bg-accent/15 text-fg-accent font-semibold'
                    : 'text-fg-primary hover:bg-bg-elevated'
                }`;

                if (item.path) {
                  return (
                    <Link
                      key={item.id}
                      href={item.path}
                      onClick={closeMenu}
                      aria-current={isActive ? 'page' : undefined}
                      className={rowClass}
                    >
                      <span className="flex items-center gap-3 min-w-0">
                        <NavIcon
                          size={18}
                          aria-hidden="true"
                          className={isActive ? 'text-fg-accent' : 'text-fg-muted'}
                        />
                        <span className="truncate">{label}</span>
                      </span>
                      <ArrowRight size={14} aria-hidden="true" className="text-fg-muted shrink-0" />
                    </Link>
                  );
                }
                return (
                  <a
                    key={item.id}
                    href={`/#${item.hash}`}
                    onClick={(e) => handleHashClick(e, item.hash)}
                    className={rowClass}
                  >
                    <span className="flex items-center gap-3 min-w-0">
                      <NavIcon size={18} aria-hidden="true" className="text-fg-muted" />
                      <span className="truncate">{label}</span>
                    </span>
                    <ArrowRight size={14} aria-hidden="true" className="text-fg-muted shrink-0" />
                  </a>
                );
              })}
            </div>

            {/* Platform Modules */}
            <div className="py-4 border-t border-border-subtle space-y-1">
              <p className="px-2 pb-1.5 text-[11px] font-mono font-semibold uppercase tracking-[0.14em] text-fg-muted">
                {t('nav.menuModules', 'Platform & Modules')}
              </p>
              {DRAWER_MODULES.map((item) => {
                const ModuleIcon = item.Icon;
                const isActive = pathname === item.path;
                return (
                  <Link
                    key={item.path}
                    href={item.path}
                    onClick={closeMenu}
                    aria-current={isActive ? 'page' : undefined}
                    className={`flex items-start gap-3 px-3 py-2 rounded-xl min-h-[44px] transition-[background-color,color,transform] duration-150 active:scale-[0.99] focus-ring-standard ${
                      isActive
                        ? 'bg-accent/15 text-fg-accent font-semibold'
                        : 'text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated'
                    }`}
                  >
                    <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border-subtle bg-bg-muted/80 text-fg-accent">
                      <ModuleIcon size={16} aria-hidden="true" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block text-sm font-medium text-fg-primary truncate">
                        {t(`nav.${item.key}`, item.id)}
                      </span>
                      <span className="block text-xs text-fg-muted line-clamp-1">
                        {t(`nav.${item.descKey}`, item.fallbackDesc)}
                      </span>
                    </span>
                  </Link>
                );
              })}
            </div>

            {/* Pinned Bottom Conversion Dock */}
            <div className="mt-auto pt-4 border-t border-border-subtle space-y-2.5">
              <Link
                href="/pilot"
                onClick={closeMenu}
                className="w-full bg-accent hover:bg-accent-hover text-fg-inverse font-sans font-semibold text-sm px-5 py-3 rounded-full flex items-center justify-center gap-2 min-h-[48px] active:scale-[0.98] cos-header-cta focus-ring-standard"
              >
                <span>{t('nav.requestPilot', 'Request a Pilot')}</span>
                <ArrowUpRight size={16} aria-hidden="true" className="cos-header-cta-arrow" />
              </Link>

              <Link
                href="/platform/esg"
                onClick={closeMenu}
                className="w-full border border-border-strong bg-bg-muted hover:bg-bg-elevated text-fg-primary font-sans font-semibold text-sm px-5 py-3 rounded-full flex items-center justify-center gap-2 transition-[background-color,transform] duration-150 active:scale-[0.98] min-h-[48px] focus-ring-standard"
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
