'use client';

// The workspace frame: navigation rail, command header, page. The frame is dark in both themes; the page follows the
// chosen theme. The page uses the full width: text has its own reading width, tables and charts take the rest.
import { useCallback, useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { usePathname } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import ErrorBoundary from '../ErrorBoundary';
import NavigationRail from './NavigationRail';
import CommandHeader from './CommandHeader';
import MobileTabBar from './MobileTabBar';
import RouteTransitionOutlet from './RouteTransitionOutlet';
import { safeGetItem, safeSetItem } from '../../lib/safeStorage';
import { AppShellContext, WorkspaceProvider } from '../../context/WorkspaceContext';
import { RouteStatusBanner } from './navParts';

// Closed by default, so their code is downloaded when somebody opens them.
const MobileDrawer = dynamic(() => import('./MobileDrawer'), { ssr: false });
const CommandPalette = dynamic(() => import('./CommandPalette'), { ssr: false });
const DevGridOverlay = process.env.NODE_ENV === 'development' ? dynamic(() => import('../ui/DevGridOverlay'), { ssr: false }) : () => null;

export function AppShell({ children }) {
  const { t } = useTranslation();
  const [collapsed, setCollapsed] = useState(false);
  // Until this is known, public/theme-init.js gives the rail its final width, so nothing moves.
  const [railReady, setRailReady] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const pathname = usePathname() || '/';

  useEffect(() => {
    const saved = safeGetItem('carbonos-sidebar-collapsed');
    setCollapsed(saved === null ? window.innerWidth < 1280 : saved === 'true');
    setRailReady(true);
  }, []);

  const toggleCollapsed = useCallback(() => setCollapsed((prev) => {
    safeSetItem('carbonos-sidebar-collapsed', String(!prev));
    return !prev;
  }), []);

  useEffect(() => { setMenuOpen(false); }, [pathname]);

  // Ctrl/Cmd+B folds the rail, Ctrl/Cmd+K opens the command palette.
  useEffect(() => {
    const onKey = (e) => {
      if (!(e.ctrlKey || e.metaKey)) return;
      if (e.key.toLowerCase() === 'b') { e.preventDefault(); toggleCollapsed(); }
      if (e.key.toLowerCase() === 'k') { e.preventDefault(); setPaletteOpen((open) => !open); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [toggleCollapsed]);

  return (
    <WorkspaceProvider>
      <div className="flex min-h-screen min-w-0 overflow-x-clip bg-bg-canvas text-fg-primary antialiased">
        <a href="#dashboard-main" className="sr-only z-[9999] rounded-control bg-accent px-4 py-2 font-semibold text-fg-inverse focus:not-sr-only focus:fixed focus:left-4 focus:top-4">{t('a11y.skip')}</a>
        <NavigationRail collapsed={collapsed} pending={!railReady} onToggleCollapse={toggleCollapsed} />
        <div className="flex min-w-0 flex-1 flex-col">
          <CommandHeader onOpenMenu={() => setMenuOpen(true)} onOpenPalette={() => setPaletteOpen(true)} />
          <main id="dashboard-main" className="flex w-full min-w-0 flex-1 flex-col px-4 pb-24 pt-5 sm:px-6 md:pb-12 xl:px-8 3xl:px-12">
            <AppShellContext.Provider value={true}>
              <RouteStatusBanner pathname={pathname} />
              <ErrorBoundary>
                <RouteTransitionOutlet>{children}</RouteTransitionOutlet>
              </ErrorBoundary>
            </AppShellContext.Provider>
          </main>
        </div>
        {menuOpen && <MobileDrawer onClose={() => setMenuOpen(false)} />}
        <MobileTabBar onOpenDrawer={() => setMenuOpen(true)} />
        {paletteOpen && <CommandPalette isOpen onClose={() => setPaletteOpen(false)} />}
        <DevGridOverlay />
      </div>
    </WorkspaceProvider>
  );
}

export default AppShell;
