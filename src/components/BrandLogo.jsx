'use client';

import React from 'react';
import { useTheme } from '../context/ThemeContext';
import { BRAND } from '../config/brand';

// The two editions in the site's own frame are smaller copies (three times their display size) of the PNG masters.
const LOGO_ASSETS = {
  // Lockup B — Horizontal (headers, footers, navigation bars; screen min >= 140px wide)
  light: { src: '/logo-light.png', width: 921, height: 203, minWidthClass: 'min-w-[140px]' },
  dark: { src: '/logo-dark.webp', width: 921, height: 203, minWidthClass: 'min-w-[140px]' },
  mono: { src: '/logo-mono.png', width: 921, height: 203, minWidthClass: 'min-w-[140px]' },

  // Lockup C — Icon only (avatars, collapsed sidebar, compact footer; screen min >= 24px wide)
  'mark-light': { src: '/logo-mark-light.png', width: 256, height: 256, minWidthClass: 'min-w-[24px]' },
  'mark-dark': { src: '/logo-mark-dark.webp', width: 256, height: 256, minWidthClass: 'min-w-[24px]' },
  'mark-mono': { src: '/logo-mark-mono.png', width: 256, height: 256, minWidthClass: 'min-w-[24px]' },

  // Lockup A — Primary stacked (covers, signage; screen min >= 100px wide)
  'stacked-light': { src: '/logo-stacked-light.png', width: 508, height: 680, minWidthClass: 'min-w-[100px]' },
  'stacked-dark': { src: '/logo-stacked-dark.png', width: 508, height: 680, minWidthClass: 'min-w-[100px]' },
  'stacked-mono': { src: '/logo-stacked-mono.png', width: 508, height: 680, minWidthClass: 'min-w-[100px]' },

  // Lockup D — Wordmark only (running text, partner strips; screen min >= 80px wide)
  'wordmark-light': { src: '/logo-wordmark-light.png', width: 720, height: 122, minWidthClass: 'min-w-[80px]' },
  'wordmark-dark': { src: '/logo-wordmark-dark.png', width: 720, height: 122, minWidthClass: 'min-w-[80px]' },
  'wordmark-mono': { src: '/logo-wordmark-mono.png', width: 720, height: 122, minWidthClass: 'min-w-[80px]' },
};

/**
 * Official CarbonZero Icon Mark (Brand Guideline v1.0, Lockup C).
 * Renders the untouched master artwork extracted from carbonzero-brand-guideline.pdf.
 */
export function CarbonOSSymbol({ className = 'w-7 h-7', tone = 'auto', loading = 'eager' }) {
  const { theme } = useTheme();
  const isLight = theme === 'light';

  const src =
    tone === 'mono'
      ? isLight
        ? '/logo-mark-mono.png'
        : '/logo-mark-dark.png'
      : tone === 'dark'
        ? '/logo-mark-dark.png'
        : tone === 'light'
          ? '/logo-mark-light.png'
          : isLight
            ? '/logo-mark-light.png'
            : '/logo-mark-dark.png';

  return (
    <img
      src={src}
      alt=""
      width={256}
      height={256}
      aria-hidden="true"
      loading={loading}
      decoding="async"
      className={`shrink-0 object-contain select-none ${className}`}
    />
  );
}

/**
 * Official CarbonZero Master Logo Artwork (Brand Guideline v1.0).
 * - Full-colour (CarbonZero Green) horizontal/icon/stacked/wordmark lockups on White, Mist, or Cloud surfaces.
 * - Reversed white lockups on CarbonZero Green, Deep Forest, or dark-mode surfaces.
 * - One-colour black mono edition on light surfaces (auto-reverses to white in dark mode).
 *   Exact colour values live in the brand guideline and the PNG masters, not in component markup.
 * - Preserves clear space (py-1 px-0.5), minimum screen widths (>=140px horizontal, >=24px icon-only),
 *   and exact aspect ratio with zero shadows, gradients, outlines, or distortion.
 */
const BrandLogo = ({
  variant = 'auto',
  heightClass = 'h-8',
  showBdBadge = false,
  badgeClassName = '',
  alt = BRAND.logoText,
  className = '',
  loading = 'eager',
}) => {
  const { theme } = useTheme();
  const isLight = theme === 'light';

  let resolvedKey = variant;
  if (variant === 'auto') {
    resolvedKey = isLight ? 'light' : 'dark';
  } else if (variant === 'mono') {
    resolvedKey = isLight ? 'mono' : 'dark';
  } else if (variant === 'mark') {
    resolvedKey = isLight ? 'mark-light' : 'mark-dark';
  } else if (variant === 'mark-mono') {
    resolvedKey = isLight ? 'mark-mono' : 'mark-dark';
  } else if (variant === 'stacked') {
    resolvedKey = isLight ? 'stacked-light' : 'stacked-dark';
  } else if (variant === 'stacked-mono') {
    resolvedKey = isLight ? 'stacked-mono' : 'stacked-dark';
  } else if (variant === 'wordmark') {
    resolvedKey = isLight ? 'wordmark-light' : 'wordmark-dark';
  } else if (variant === 'wordmark-mono') {
    resolvedKey = isLight ? 'wordmark-mono' : 'wordmark-dark';
  }

  const asset = LOGO_ASSETS[resolvedKey] || LOGO_ASSETS.dark;
  const isLightEdition =
    resolvedKey === 'light' ||
    resolvedKey === 'mark-light' ||
    resolvedKey === 'stacked-light' ||
    resolvedKey === 'wordmark-light' ||
    resolvedKey === 'mono' ||
    resolvedKey === 'mark-mono' ||
    resolvedKey === 'stacked-mono' ||
    resolvedKey === 'wordmark-mono';

  return (
    <span className={`inline-flex items-center gap-3 min-w-0 shrink-0 py-1 px-0.5 ${className}`}>
      <img
        src={asset.src}
        alt={alt}
        width={asset.width}
        height={asset.height}
        aria-hidden={alt === '' ? 'true' : undefined}
        loading={loading}
        decoding="async"
        className={`${heightClass} w-auto ${asset.minWidthClass} object-contain select-none shrink-0`}
      />

      {showBdBadge && (
        <span
          className={`font-mono text-caption font-bold px-1.5 py-0.5 rounded tracking-widest uppercase leading-none shrink-0 whitespace-nowrap border ${
            isLightEdition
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
