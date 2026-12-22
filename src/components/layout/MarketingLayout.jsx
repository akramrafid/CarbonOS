'use client';

import React from 'react';
import Navbar from '../Navbar';
import Footer from '../Footer';
import ErrorBoundary from '../ErrorBoundary';
import DevGridOverlay from '../ui/DevGridOverlay';
import RouteTransitionOutlet from './RouteTransitionOutlet';

/**
 * Persistent Marketing Layout Shell (Next.js App Router)
 * The Navbar and Footer remain mounted across route transitions while
 * RouteTransitionOutlet animates the inner route children.
 */
export function MarketingLayout({ children }) {
  return (
    <div className="bg-bg-canvas min-h-screen text-fg-primary font-sans selection:bg-accent selection:text-bg-canvas flex flex-col justify-between min-w-0 overflow-x-clip">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-4 z-[9999] px-4 py-2 bg-accent text-fg-inverse font-semibold rounded-lg shadow-xl focus-ring-standard"
      >
        Skip to main content
      </a>
      <Navbar />
      <main className="flex-1 min-h-screen w-full flex flex-col min-w-0" id="main-content">
        <ErrorBoundary>
          <RouteTransitionOutlet mode="marketing">{children}</RouteTransitionOutlet>
        </ErrorBoundary>
      </main>
      <Footer />
      <DevGridOverlay />
    </div>
  );
}

export default MarketingLayout;
