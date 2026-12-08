'use client';

import React from 'react';
import { useTheme } from '../context/ThemeContext';

/**
 * Official CarbonOS Brand Mark & Wordmark (Phase 01C Brand System).
 * - Precision orbital aperture symbol + calibrated telemetry core node (< 1 KB inline SVG).
 * - Supports dark (Obsidian Forest), light (Editorial Ivory), monochrome, and icon-only mark variants.
 * - Enforces minimum clear space (py-1 px-0.5) and minimum rendering widths (>=120px lockup, >=24px mark).
 * - Zero hardcoded raw hex colors: derives colors from semantic design tokens.
 */
export function CarbonOSSymbol({ className = 'w-7 h-7', tone = 'auto' }) {
  const outerClass =
    tone === 'mono'
      ? 'text-current'
      : tone === 'dark'
        ? 'text-fg-primary'
        : tone === 'light'
          ? 'text-fg-primary'
          : 'text-fg-primary';

  const innerClass =
    tone === 'mono'
      ? 'text-current opacity-65'
      : 'text-secondary-accent';

  const coreClass =
    tone === 'mono'
      ? 'text-current'
      : 'text-accent';

  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      aria-hidden="true"
      className={`shrink-0 ${className}`}
    >
      <path
        d="M23.5 9.8A9.5 9.5 0 1 0 23.5 22.2"
        stroke="currentColor"
        strokeWidth="2.6"
        strokeLinecap="round"
        className={outerClass}
      />
      <path
        d="M19.6 12.4A5.2 5.2 0 1 0 19.6 19.6"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        className={innerClass}
      />
      <circle cx="16" cy="16" r="2.3" fill="currentColor" className={coreClass} />
      <path
        d="M21.2 16h5.2"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        className={coreClass}
      />
    </svg>
  );
}

const HEIGHT_TO_ICON = {
  'h-5': 'w-5 h-5',
  'h-6': 'w-6 h-6',
  'h-7': 'w-7 h-7',
  'h-8': 'w-8 h-8',
  'h-9': 'w-9 h-9',
  'h-10': 'w-10 h-10',
};

const BrandLogo = ({
  variant = 'auto',
  heightClass = 'h-8',
  showBdBadge = false,
  showTagline = false,
  badgeClassName = '',
  alt = 'CarbonOS',
  className = '',
}) => {
  const { theme } = useTheme();
  const isLight = theme === 'light';

  const isMark =
    variant === 'mark' ||
    variant === 'mark-dark' ||
    variant === 'mark-light' ||
    variant === 'mark-mono';

  const isMono = variant === 'mono' || variant === 'mark-mono';
  const resolvedTone = isMono
    ? 'mono'
    : variant === 'light' || variant === 'mark-light'
      ? 'light'
      : variant === 'dark' || variant === 'mark-dark'
        ? 'dark'
        : isLight
          ? 'light'
          : 'dark';

  const iconSizeClass = HEIGHT_TO_ICON[heightClass] || 'w-7 h-7';

  return (
    <span
      role="img"
      aria-label={alt}
      className={`inline-flex items-center gap-2.5 min-w-0 shrink-0 py-1 select-none ${
        isMark ? 'min-w-[24px]' : 'min-w-[120px]'
      } ${className}`}
    >
      <CarbonOSSymbol className={iconSizeClass} tone={resolvedTone} />

      {!isMark && (
        <span className="flex flex-col leading-none">
          <span
            className={`font-display font-bold tracking-tight text-lg leading-none ${
              isMono ? 'text-current' : 'text-fg-primary'
            }`}
          >
            Carbon
            <span className={isMono ? 'text-current opacity-80' : 'text-accent'}>OS</span>
          </span>
          {showTagline && (
            <span className="font-mono text-[9px] uppercase tracking-[0.14em] text-fg-muted mt-1 leading-none">
              Measure. Verify. Transform.
            </span>
          )}
        </span>
      )}

      {showBdBadge && (
        <span
          className={`font-mono text-[9px] font-bold px-1.5 py-0.5 rounded tracking-widest uppercase leading-none shrink-0 whitespace-nowrap border ${
            resolvedTone === 'light'
              ? 'bg-accent/10 border-accent/25 text-accent'
              : 'bg-accent/15 border-accent/30 text-accent'
          } ${badgeClassName}`}
        >
          BD
        </span>
      )}
    </span>
  );
};

export default BrandLogo;
