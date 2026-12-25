'use client';

// The frame of the public pages: header, page, footer.
import { useTranslation } from 'react-i18next';
import Navbar from '../Navbar';
import Footer from '../Footer';
import ErrorBoundary from '../ErrorBoundary';
import RouteTransitionOutlet from './RouteTransitionOutlet';

export function MarketingLayout({ children }) {
  const { t } = useTranslation();
  return (
    <div className="flex min-h-screen min-w-0 flex-col overflow-x-clip bg-bg-canvas text-fg-primary">
      <a href="#main-content" className="sr-only z-[9999] rounded-control bg-accent px-4 py-2 font-semibold text-fg-inverse focus:not-sr-only focus:fixed focus:left-4 focus:top-4">{t('a11y.skip')}</a>
      <Navbar />
      <main id="main-content" className="flex w-full min-w-0 flex-1 flex-col">
        <ErrorBoundary>
          <RouteTransitionOutlet>{children}</RouteTransitionOutlet>
        </ErrorBoundary>
      </main>
      <Footer />
    </div>
  );
}

export default MarketingLayout;
