'use client';

import React, { createContext, useState, useEffect, useCallback } from 'react';
import dynamic from 'next/dynamic';
import { usePathname } from 'next/navigation';
import ErrorBoundary from '../ErrorBoundary';
import DashboardSidebar from './DashboardSidebar';
import TopBar from './TopBar';
import MobileTabBar from './MobileTabBar';
import RouteTransitionOutlet from './RouteTransitionOutlet';
import { safeGetItem, safeSetItem } from '../../lib/safeStorage';
import { WorkspaceProvider } from '../../context/WorkspaceContext';
import { RouteStatusBanner } from './navParts';

// Closed-by-default overlays and desktop-only slim footer load on demand instead of inflating mobile shell JS.
const MobileDrawer = dynamic(() => import('./MobileDrawer'), { ssr: false });
const CommandPalette = dynamic(() => import('./CommandPalette'), { ssr: false });
const DevGridOverlay = dynamic(() => import('../ui/DevGridOverlay'), { ssr: false });
const Footer = dynamic(() => import('../Footer'), { ssr: false });

export const DashboardLayoutContext = createContext(false);

/**
 * Persistent Dashboard Layout Shell (Next.js App Router)
 */
export function DashboardLayout({ children }) {
  const [collapsed, setCollapsed] = useState(false);
  // Until this is known, public/theme-init.js gives the sidebar its final width, so nothing moves.
  const [sidebarReady, setSidebarReady] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);
  const [isDesktopViewport, setIsDesktopViewport] = useState(false);
  const pathname = usePathname() || '/';

  // Hydrate saved sidebar collapse state after mount so SSR and initial client render always match
  useEffect(() => {
    try {
      const saved = safeGetItem('carbonos-sidebar-collapsed');
      if (saved !== null) {
        setCollapsed(saved === 'true');
      } else if (typeof window !== 'undefined' && window.innerWidth < 1280) {
        setCollapsed(true);
      }
    } catch {
      // Ignore storage access failures
    }
    setSidebarReady(true);
  }, []);

  // Only load the desktop-only slim footer chunk when the viewport is md+ (>=768px)
  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return undefined;
    const mq = window.matchMedia('(min-width: 768px)');
    const sync = () => setIsDesktopViewport(mq.matches);
    sync();
    mq.addEventListener?.('change', sync);
    return () => mq.removeEventListener?.('change', sync);
  }, []);

  const toggleCollapsed = useCallback(() => {
    setCollapsed((prev) => {
      const next = !prev;
      safeSetItem('carbonos-sidebar-collapsed', String(next));
      return next;
    });
  }, []);

  // Close mobile drawer on route change
  useEffect(() => {
    setMobileDrawerOpen(false);
  }, [pathname]);

  // Global Keyboard Shortcuts (Ctrl/Cmd+B for sidebar, Ctrl/Cmd+K for command palette)
  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') {
        e.preventDefault();
        toggleCollapsed();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCommandPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [toggleCollapsed]);

  return (
    <WorkspaceProvider>
    <div className="min-h-screen bg-bg-canvas text-fg-primary font-sans flex flex-col antialiased selection:bg-accent selection:text-bg-canvas min-w-0 overflow-x-clip">
      {/* Accessibility: Skip to Content */}
      <a
        href="#dashboard-main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 z-[9999] px-4 py-2 bg-accent text-fg-inverse font-semibold rounded-lg shadow-xl focus-ring-standard"
      >
        Skip to main content
      </a>

      <div className="flex-1 flex w-full relative min-w-0">
        {/* Persistent Desktop & Tablet Sidebar */}
        <DashboardSidebar
          collapsed={collapsed}
          pending={!sidebarReady}
          onToggleCollapse={toggleCollapsed}
        />

        {/* Main Content Area */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* Top Bar with Breadcrumbs, Search, Telemetry Alerts, and Actions */}
          <TopBar
            onOpenMobileDrawer={() => setMobileDrawerOpen(true)}
            onOpenCommandPalette={() => setCommandPaletteOpen(true)}
          />

          {/* Dynamic Page Outlet with compact density padding */}
          <main
            id="dashboard-main"
            className="flex-1 md:min-h-[calc(100vh-4rem)] px-4 pt-3 sm:px-5 sm:pt-4 lg:px-6 lg:pt-4 pb-20 md:pb-6 max-w-[1600px] w-full mx-auto min-w-0 flex flex-col"
          >
            <DashboardLayoutContext.Provider value={true}>
              <RouteStatusBanner pathname={pathname} />
              <ErrorBoundary>
                <RouteTransitionOutlet mode="dashboard">{children}</RouteTransitionOutlet>
              </ErrorBoundary>
            </DashboardLayoutContext.Provider>
          </main>

          {/* Slim Workspace Footer (Product Mode — desktop md+ only) */}
          {isDesktopViewport && (
            <div className="hidden md:block">
              <Footer variant="slim" />
            </div>
          )}
        </div>
      </div>

      {/* Mobile Drawer Navigation (chunk loads on demand when opened) */}
      {mobileDrawerOpen && (
        <MobileDrawer
          isOpen={mobileDrawerOpen}
          onClose={() => setMobileDrawerOpen(false)}
        />
      )}

      {/* Mobile Bottom Tab Bar (<768px) */}
      <MobileTabBar
        onOpenDrawer={() => setMobileDrawerOpen(true)}
      />

      {/* Global Command Palette (⌘K; chunk loads on demand when opened) */}
      {commandPaletteOpen && (
        <CommandPalette
          isOpen={commandPaletteOpen}
          onClose={() => setCommandPaletteOpen(false)}
        />
      )}

      {/* Dev Grid & Spacing Overlay (Toggled with 'G' key) */}
      <DevGridOverlay />
    </div>
    </WorkspaceProvider>
  );
}

export default DashboardLayout;
