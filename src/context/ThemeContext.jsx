'use client';

import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';

const ThemeContext = createContext();

export const THEME_STORAGE_KEY = 'carbonos-theme';
export const VALID_THEME_MODES = ['light', 'dark', 'system'];
export const THEME_TRANSITION_MS = 200;

export function getSystemTheme() {
  if (typeof window === 'undefined' || !window.matchMedia) return 'light';
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

export function resolveThemeMode(mode, systemTheme = getSystemTheme()) {
  if (mode === 'light' || mode === 'dark') return mode;
  return systemTheme === 'light' ? 'light' : 'dark';
}

export function applyThemeToDom(mode, resolvedTheme) {
  if (typeof document === 'undefined') return;
  const root = document.documentElement;
  root.setAttribute('data-theme', resolvedTheme);
  root.setAttribute('data-theme-mode', mode);
  root.style.colorScheme = resolvedTheme;

  if (resolvedTheme === 'dark') {
    root.classList.add('dark');
    root.classList.remove('light');
  } else {
    root.classList.remove('dark');
    root.classList.add('light');
  }

  try {
    localStorage.setItem(THEME_STORAGE_KEY, mode);
  } catch {
    // Storage unavailable or disabled
  }
}

export const useTheme = () => {
  const context = useContext(ThemeContext);
  if (!context) throw new Error('useTheme must be used within a ThemeProvider');
  return context;
};

export const ThemeProvider = ({ children }) => {
  // Start with SSR-deterministic defaults ('system' / 'light') so hydration never mismatches;
  // inline head script handles pre-paint theming and effect below syncs saved/OS preference immediately on mount.
  const [mode, setModeState] = useState('system');
  const [systemTheme, setSystemTheme] = useState('light');
  const [hydrated, setHydrated] = useState(false);
  const transitionTimerRef = useRef(null);
  const modeRef = useRef(mode); // the latest choice, also between two quick clicks
  useEffect(() => { modeRef.current = mode; }, [mode]);

  const resolvedTheme = resolveThemeMode(mode, systemTheme);

  useEffect(() => {
    try {
      const saved = localStorage.getItem(THEME_STORAGE_KEY) || localStorage.getItem('theme');
      if (saved === 'light' || saved === 'dark' || saved === 'system') {
        setModeState(saved);
      }
    } catch {
      // Storage unavailable
    }
    setSystemTheme(getSystemTheme());
    setHydrated(true);
  }, []);

  const triggerThemeCrossfade = useCallback(() => {
    if (typeof document === 'undefined') return;
    const root = document.documentElement;
    root.classList.add('theme-transitioning');
    if (transitionTimerRef.current) {
      clearTimeout(transitionTimerRef.current);
    }
    transitionTimerRef.current = setTimeout(() => {
      root.classList.remove('theme-transitioning');
      transitionTimerRef.current = null;
    }, THEME_TRANSITION_MS);
  }, []);

  // Apply resolved theme and color-scheme to documentElement once hydrated
  useEffect(() => {
    if (!hydrated) return;
    applyThemeToDom(mode, resolvedTheme);
  }, [hydrated, mode, resolvedTheme]);

  // Listen to OS color-scheme changes
  useEffect(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return undefined;
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');

    const handleMediaChange = (e) => {
      const nextSys = e.matches ? 'dark' : 'light';
      setSystemTheme(nextSys);
    };

    if (typeof mediaQuery.addEventListener === 'function') {
      mediaQuery.addEventListener('change', handleMediaChange);
      return () => mediaQuery.removeEventListener('change', handleMediaChange);
    }
    return undefined;
  }, []);

  // Sync theme preference across browser tabs via storage event
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;
    const handleStorage = (e) => {
      if ((e.key === THEME_STORAGE_KEY || e.key === 'theme') && VALID_THEME_MODES.includes(e.newValue)) {
        const nextMode = e.newValue;
        const nextResolved = resolveThemeMode(nextMode, getSystemTheme());
        triggerThemeCrossfade();
        applyThemeToDom(nextMode, nextResolved);
        setModeState(nextMode);
      }
    };
    window.addEventListener('storage', handleStorage);
    return () => window.removeEventListener('storage', handleStorage);
  }, [triggerThemeCrossfade]);

  // Cleanup crossfade timer on unmount
  useEffect(() => {
    return () => {
      if (transitionTimerRef.current) {
        clearTimeout(transitionTimerRef.current);
      }
    };
  }, []);

  // Colours fade for 200 ms and the page stays usable meanwhile. A view transition was used here before: its snapshot lay
  // over the page for 620 ms and swallowed every click, e.g. on the language button (docs/carbonos-v4/p03, report 08).
  const change = useCallback((pick) => {
    const nextMode = pick(modeRef.current);
    modeRef.current = nextMode;
    triggerThemeCrossfade();
    applyThemeToDom(nextMode, resolveThemeMode(nextMode, getSystemTheme()));
    setModeState(nextMode);
  }, [triggerThemeCrossfade]);

  const setTheme = useCallback((nextMode) => change(() => (VALID_THEME_MODES.includes(nextMode) ? nextMode : 'dark')), [change]);
  const toggleTheme = useCallback(() => change((prev) => (resolveThemeMode(prev, getSystemTheme()) === 'dark' ? 'light' : 'dark')), [change]);

  return (
    <ThemeContext.Provider
      value={{
        theme: resolvedTheme,
        resolvedTheme,
        mode,
        themeMode: mode,
        setTheme,
        toggleTheme,
        isDark: resolvedTheme === 'dark',
        isLight: resolvedTheme === 'light',
        isSystem: mode === 'system',
      }}
    >
      {children}
    </ThemeContext.Provider>
  );
};

export default ThemeContext;
