'use client';

// The page inside the persistent shell. A new route fades in (CSS, off for reduced motion), its heading takes the focus
// and its name is announced. Next.js keeps the last page until the next one is ready and restores the scroll position.
import { useEffect, useRef, useState } from 'react';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { useRoutePrefetcher } from '../../lib/routePrefetch';
import TopProgressBar from './TopProgressBar';

export function RouteTransitionOutlet({ children }) {
  const pathname = usePathname() || '/';
  const { t } = useTranslation();
  const page = useRef(null);
  const [first] = useState(pathname);
  const [arrival, setArrival] = useState(null); // the route announced last; null until somebody navigates
  useRoutePrefetcher(pathname);

  const shown = useRef(pathname);
  useEffect(() => {
    if (shown.current === pathname) return undefined;
    shown.current = pathname;
    const timer = setTimeout(() => {
      const heading = page.current?.querySelector('h1');
      if (!heading) return;
      if (!heading.hasAttribute('tabindex')) heading.setAttribute('tabindex', '-1');
      heading.focus({ preventScroll: true });
      setArrival(heading.textContent.trim());
    }, 60);
    return () => clearTimeout(timer);
  }, [pathname]);

  return (
    <>
      <TopProgressBar />
      <div role="status" aria-live="polite" aria-atomic="true" className="sr-only" data-testid="route-announcer">
        {arrival && t('a11y.navigatedTo', { page: arrival })}
      </div>
      <div ref={page} key={pathname} data-route-path={pathname} className={`flex w-full min-w-0 flex-1 flex-col ${arrival !== null || pathname !== first ? 'animate-page' : ''}`}>
        {children}
      </div>
    </>
  );
}

export default RouteTransitionOutlet;
