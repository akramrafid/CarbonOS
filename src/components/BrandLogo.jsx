'use client';

import React from 'react';
import { useTheme } from '../context/ThemeContext';

const LOGO_ASSETS = {
  light: { src: '/logo-light.png', width: 921, height: 203 },
  dark: { src: '/logo-dark.png', width: 921, height: 203 },
  'mark-light': { src: '/logo-mark-light.png', width: 219, height: 219 },
  'mark-dark': { src: '/logo-mark-dark.png', width: 219, height: 219 },
};

/**
 * Official CarbonZero master logo artwork (Brand Guideline v1.0).
 * - Full colour (accent token) horizontal/icon lockup on White, Mist, or Cloud surfaces.
 * - Reversed light (text-inverse token) lockup on CarbonZero Green, Deep Forest, or dark surfaces.
 * - Enforces clear space and minimum screen widths (>=140px horizontal, >=24px icon-only).
 * - Never applies frames, badges inside clear space, shadows, gradients, or distortion.
 */
const BrandLogo = ({
  variant = 'auto',
  heightClass = 'h-8',
  showBdBadge = false,
  badgeClassName = '',
  alt = 'CarbonZero',
  className = '',
}) => {
  const { theme } = useTheme();
  const isLight = theme === 'light';

  let resolvedKey = variant;
  if (variant === 'auto') {
    resolvedKey = isLight ? 'light' : 'dark';
  } else if (variant === 'mark') {
    resolvedKey = isLight ? 'mark-light' : 'mark-dark';
  }

  const asset = LOGO_ASSETS[resolvedKey] || LOGO_ASSETS.dark;
  const isMark = resolvedKey === 'mark-light' || resolvedKey === 'mark-dark';

  return (
    <span className={`inline-flex items-center gap-3 min-w-0 shrink-0 py-1 ${className}`}>
      <img
        src={asset.src}
        alt={alt}
        width={asset.width}
        height={asset.height}
        decoding="async"
        className={`${heightClass} w-auto ${isMark ? 'min-w-[24px]' : 'min-w-[140px]'} object-contain select-none shrink-0`}
      />
      {showBdBadge && (
        <span
          className={`font-mono text-[9px] font-bold px-1.5 py-0.5 rounded tracking-widest uppercase leading-none shrink-0 whitespace-nowrap border ${
            resolvedKey === 'light' || resolvedKey === 'mark-light'
              ? 'bg-accent/10 border-accent/25 text-accent'
              : 'bg-emerald/15 border-emerald/30 text-emerald'
          } ${badgeClassName}`}
        >
          BD
        </span>
      )}
    </span>
  );
};

export default BrandLogo;
