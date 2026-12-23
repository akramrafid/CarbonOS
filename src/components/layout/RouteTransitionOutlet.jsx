'use client';

import React, {
  useState,
  useEffect,
  useRef,
  useTransition,
} from 'react';
import { usePathname } from 'next/navigation';
import { AnimatePresence, m, useReducedMotion } from 'framer-motion';
import {
  computeRouteDirection,
  createRouteTransitionVariants,
} from '../../lib/motion';
import { useRoutePrefetcher } from '../../lib/routePrefetch';
import { findNavItemByRoute } from '../../config/nav.config';
import TopProgressBar from './TopProgressBar';

const SCROLL_STORAGE_KEY = 'carbonos-scroll-positions';
const MAX_SCROLL_ENTRIES = 30;
let scrollCache = null;
let scrollWriteTimer = null;

function readScrollMap() {
  if (scrollCache) return scrollCache;
  try {
    const raw = sessionStorage.getItem(SCROLL_STORAGE_KEY);
    scrollCache = raw ? JSON.parse(raw) : {};
    return scrollCache;
  } catch {
    scrollCache = {};
    return scrollCache;
  }
}

function flushScrollMap() {
  if (!scrollCache) return;
  try {
    const keys = Object.keys(scrollCache);
    if (keys.length > MAX_SCROLL_ENTRIES) {
      const dropCount = keys.length - MAX_SCROLL_ENTRIES;
      for (let i = 0; i < dropCount; i += 1) {
        delete scrollCache[keys[i]];
      }
    }
    sessionStorage.setItem(SCROLL_STORAGE_KEY, JSON.stringify(scrollCache));
  } catch {}
}

function saveScrollPosition(key, pathname, y) {
  const map = readScrollMap();
  if (key) map[`key:${key}`] = y;
  if (pathname) map[`path:${pathname}`] = y;
  if (scrollWriteTimer) clearTimeout(scrollWriteTimer);
  scrollWriteTimer = setTimeout(() => {
    scrollWriteTimer = null;
    flushScrollMap();
  }, 180);
}

function getSavedScrollPosition(key, pathname) {
  const map = readScrollMap();
  if (key && typeof map[`key:${key}`] === 'number') {
    return map[`key:${key}`];
  }
  if (pathname && typeof map[`path:${pathname}`] === 'number') {
    return map[`path:${pathname}`];
  }
  return 0;
}

function formatFallbackTitle(pathname = '/') {
  if (pathname === '/') return 'Home';
  const navMatch = findNavItemByRoute(pathname);
  if (navMatch?.label) return navMatch.label;
  const lastSegment = pathname.split('/').filter(Boolean).pop() || 'Page';
  return lastSegment
    .replace(/[-_]/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/**
 * Inner lifecycle helper rendered inside `<m.div key={displayedLocation.pathname}>`
 * so its effect runs ONLY after `AnimatePresence mode="wait"` finishes exiting the previous
 * route and the new route's DOM is mounted.
 */
function RouteMountEffect({
  displayedLocation,
  navigationType,
  containerRef,
  isInitialMountRef,
  isRestoringScrollRef,
  onAnnounce,
}) {
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;

    if (isInitialMountRef.current) {
      isInitialMountRef.current = false;
      isRestoringScrollRef.current = false;
      return undefined;
    }

    // 1. Scroll restoration on POP (Back/Forward) vs scroll-to-top on new route
    const targetY =
      navigationType === 'POP'
        ? getSavedScrollPosition(displayedLocation.key, displayedLocation.pathname)
        : 0;

    window.scrollTo({ top: targetY, left: 0, behavior: 'instant' });

    // 2. Focus primary <h1> and announce route change via aria-live once the new route DOM settles
    let settled = false;
    const syncScrollAndFocus = () => {
      if (settled) return;
      settled = true;
      window.scrollTo({ top: targetY, left: 0, behavior: 'instant' });
      isRestoringScrollRef.current = false;

      const rootEl = containerRef.current || document.querySelector('main') || document.body;
      const heading = rootEl ? rootEl.querySelector('h1') : null;
      const headingText = heading?.textContent?.trim();
      const pageTitle = headingText || formatFallbackTitle(displayedLocation.pathname);

      if (heading) {
        if (!heading.hasAttribute('tabindex')) {
          heading.setAttribute('tabindex', '-1');
          heading.classList.add('outline-none');
        }
        try {
          heading.focus({ preventScroll: true });
        } catch {}
      }

      if (typeof document !== 'undefined') {
        document.title = `${pageTitle} | CarbonOS`;
      }
      onAnnounce(`Navigated to ${pageTitle}`);
    };

    const rafId = window.requestAnimationFrame(() => {
      syncScrollAndFocus();
    });
    const timerId = setTimeout(syncScrollAndFocus, 60);

    return () => {
      window.cancelAnimationFrame(rafId);
      clearTimeout(timerId);
    };
  }, [
    displayedLocation.pathname,
    displayedLocation.key,
    navigationType,
    containerRef,
    isInitialMountRef,
    isRestoringScrollRef,
    onAnnounce,
  ]);

  return null;
}

/**
 * RouteTransitionOutlet (Next.js App Router Edition)
 *
 * Wraps the route `{children}` inside `MarketingLayout` and `DashboardLayout`:
 * - Only the content outlet transitions; the persistent shell stays mounted.
 * - Uses Framer Motion `AnimatePresence` (never combined with native View Transitions).
 * - Exit ~120ms, Enter ~220ms, 8px direction-aware vertical translate (fade-only under prefers-reduced-motion).
 * - Wraps route updates in `startTransition` to prevent blank flashes, paired with `TopProgressBar` (>150ms).
 * - Scrolls to top on new routes (`PUSH`/`REPLACE`) and restores scroll position on `POP` (Back/Forward).
 * - Moves focus to the page's primary `<h1>` and announces route changes via `aria-live="polite"`.
 */
export function RouteTransitionOutlet({ children }) {
  const pathname = usePathname() || '/';
  const prefersReducedMotion = useReducedMotion();
  const [isPending, startTransition] = useTransition();

  const [displayedLocation, setDisplayedLocation] = useState({ pathname, key: pathname });
  const [displayedChildren, setDisplayedChildren] = useState(children);
  const [direction, setDirection] = useState(1);
  const [navigationType, setNavigationType] = useState('PUSH');
  const [announcement, setAnnouncement] = useState('');

  const prevPathnameRef = useRef(pathname);
  const popPendingRef = useRef(false);
  const isInitialMountRef = useRef(true);
  const isRestoringScrollRef = useRef(false);
  const containerRef = useRef(null);

  // Track browser back/forward (popstate) so scroll restoration engages on POP
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;
    const handlePopState = () => {
      popPendingRef.current = true;
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  // Activate link hover/focus & viewport-idle chunk prefetching
  useRoutePrefetcher(pathname);

  // Set manual history scrollRestoration so browser doesn't reset scrollY during AnimatePresence exit
  useEffect(() => {
    if (typeof window !== 'undefined' && 'scrollRestoration' in window.history) {
      window.history.scrollRestoration = 'manual';
    }
  }, []);

  // Track current window scroll position continuously for the active displayed route
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;
    const handleScroll = () => {
      if (isRestoringScrollRef.current) return;
      if (pathname !== displayedLocation.pathname) return;
      saveScrollPosition(displayedLocation.key, displayedLocation.pathname, window.scrollY || 0);
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => {
      window.removeEventListener('scroll', handleScroll);
      flushScrollMap();
    };
  }, [pathname, displayedLocation.key, displayedLocation.pathname]);

  // Transition route children using React startTransition so previous view stays mounted until next chunk is ready
  useEffect(() => {
    if (pathname !== prevPathnameRef.current) {
      isRestoringScrollRef.current = true;
      const nextNavType = popPendingRef.current ? 'POP' : 'PUSH';
      popPendingRef.current = false;
      const nextDir = computeRouteDirection(prevPathnameRef.current, pathname, nextNavType);
      setNavigationType(nextNavType);
      setDirection(nextDir);

      startTransition(() => {
        setDisplayedLocation({ pathname, key: pathname });
        setDisplayedChildren(children);
      });

      prevPathnameRef.current = pathname;
    } else if (children !== displayedChildren) {
      setDisplayedChildren(children);
    }
  }, [pathname, children, displayedChildren]);

  const variants = createRouteTransitionVariants({
    direction,
    reducedMotion: Boolean(prefersReducedMotion),
  });

  return (
    <>
      {/* Slim Top Progress Bar (only visible if route transition or chunk load > 150ms) */}
      <TopProgressBar isPending={isPending} />

      {/* Screen-Reader Polite Route Change Announcer */}
      <div
        role="status"
        aria-live="polite"
        aria-atomic="true"
        className="sr-only"
        data-testid="route-announcer"
      >
        {announcement}
      </div>

      {/* Content Outlet Transition Container (Shell remains mounted outside this boundary) */}
      <div ref={containerRef} className="w-full flex-1 flex flex-col min-w-0">
        <AnimatePresence mode="wait" initial={false}>
          <m.div
            key={displayedLocation.pathname}
            variants={variants}
            initial="initial"
            animate="animate"
            exit="exit"
            className="w-full flex-1 flex flex-col min-w-0"
            data-route-path={displayedLocation.pathname}
            data-route-direction={direction}
          >
            {/* No Suspense here: the server then sent a placeholder first and the page in a hidden part, and an update
                before the swap showed a blank page. A transition keeps the last page until the next one is ready. */}
            <RouteMountEffect
              displayedLocation={displayedLocation}
              navigationType={navigationType}
              containerRef={containerRef}
              isInitialMountRef={isInitialMountRef}
              isRestoringScrollRef={isRestoringScrollRef}
              onAnnounce={setAnnouncement}
            />
            {displayedChildren}
          </m.div>
        </AnimatePresence>
      </div>
    </>
  );
}

export default RouteTransitionOutlet;
