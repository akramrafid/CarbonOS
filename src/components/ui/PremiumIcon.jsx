'use client';

import React, { useEffect, useState } from 'react';
import { PhosphorSvg, createPathIcon } from './iconRenderer';
import { NAV_ICON_NODES } from './phosphorNavPaths.generated';
import {
  P_ArrowLeft_regular,
  P_ArrowRight_regular,
  P_ArrowSquareOut_regular,
  P_ArrowUpRight_regular,
  P_Bell_duotone,
  P_BookOpenText_duotone,
  P_Calculator_duotone,
  P_CaretDown_bold,
  P_CaretLeft_bold,
  P_CaretRight_bold,
  P_CheckCircle_duotone,
  P_Copy_regular,
  P_Cpu_duotone,
  P_DownloadSimple_regular,
  P_EnvelopeSimple_duotone,
  P_FileMagnifyingGlass_duotone,
  P_Fingerprint_duotone,
  P_Invoice_duotone,
  P_List_regular,
  P_MagnifyingGlass_regular,
  P_MapPin_duotone,
  P_Monitor_duotone,
  P_MoonStars_duotone,
  P_NotePencil_duotone,
  P_ShieldCheck_duotone,
  P_ShieldWarning_duotone,
  P_SignIn_regular,
  P_Stack_duotone,
  P_Sun_duotone,
  P_UsersThree_duotone,
  P_Warning_duotone,
  P_XCircle_regular,
} from './phosphorIcons.generated';

let fullCatalogPromise = null;
function loadFullCatalog() {
  if (!fullCatalogPromise) {
    fullCatalogPromise = import('./phosphorPaths.generated');
  }
  return fullCatalogPromise;
}

/**
 * PremiumIcon — renders Phosphor Precision Duotone / Hairline React icons offline with zero CDN
 * requests. Navigation icons resolve synchronously from the compact 28-icon nav subset; any
 * other dynamic icon name resolves on demand from the lazy-loaded full catalog.
 */
export function PremiumIcon({
  name,
  weight,
  ...rest
}) {
  const syncNodes = !weight ? NAV_ICON_NODES[name] : null;
  const [asyncNodes, setAsyncNodes] = useState(null);

  useEffect(() => {
    if (syncNodes || !name) return undefined;
    let active = true;
    loadFullCatalog()
      .then(({ PHOSPHOR_KEY_MAP, PHOSPHOR_WEIGHT_NODES }) => {
        if (!active) return;
        const entry = PHOSPHOR_KEY_MAP[name];
        if (!entry) return;
        const [iconName, defaultWeight] = entry;
        const nodes =
          PHOSPHOR_WEIGHT_NODES[`${iconName}:${weight || defaultWeight}`] ||
          PHOSPHOR_WEIGHT_NODES[`${iconName}:${defaultWeight}`];
        if (nodes) setAsyncNodes(nodes);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [name, weight, syncNodes]);

  const nodes = syncNodes || asyncNodes;
  if (!nodes) return null;
  return <PhosphorSvg nodes={nodes} {...rest} />;
}

/**
 * Factory returning a drop-in React icon component compatible with standard
 * icon props (`size`, `weight`, `className`, `aria-hidden`, etc.).
 */
export function createPremiumIcon(iconKey, displayName, explicitWeight) {
  function BoundPremiumIcon({ size, weight, className = '', ...rest }) {
    return (
      <PremiumIcon
        name={iconKey}
        size={size}
        weight={weight || explicitWeight}
        className={className}
        {...rest}
      />
    );
  }
  BoundPremiumIcon.displayName = displayName || `Icon(${iconKey})`;
  return BoundPremiumIcon;
}

const WELL_SIZES = {
  sm: 'h-9 w-9 rounded-[10px]',
  md: 'h-11 w-11 rounded-surface',
  lg: 'h-14 w-14 rounded-surface',
};

const WELL_TONES = {
  emerald:
    'border border-border-strong/65 bg-gradient-to-b from-bg-surface via-bg-surface to-accent-muted/22 text-fg-accent shadow-[inset_0_1px_0_rgba(255,255,255,0.9),0_1px_2px_rgba(8,15,11,0.05),0_6px_14px_-6px_rgba(23,77,49,0.14)] dark:from-bg-elevated dark:via-bg-surface dark:to-bg-canvas dark:shadow-[inset_0_1px_0_rgba(255,255,255,0.10),0_8px_20px_-6px_rgba(0,0,0,0.65)] group-hover:border-accent/55 group-hover:shadow-[inset_0_1px_0_rgba(255,255,255,0.95),0_8px_18px_-6px_rgba(23,77,49,0.2)] dark:group-hover:border-accent/45',
  neutral:
    'border border-border-subtle bg-gradient-to-b from-bg-surface to-bg-muted/70 text-fg-primary shadow-[inset_0_1px_0_rgba(255,255,255,0.8),0_1px_2px_rgba(8,15,11,0.05)] dark:from-bg-elevated/80 dark:to-bg-surface/60 dark:shadow-[inset_0_1px_0_rgba(255,255,255,0.08)] group-hover:border-border-strong',
  dark:
    'border border-border-strong/60 bg-gradient-to-b from-bg-elevated/90 to-bg-surface/75 text-fg-accent shadow-[inset_0_1px_0_rgba(255,255,255,0.12),0_6px_16px_-6px_rgba(0,0,0,0.55)]',
};

/**
 * IconWell — architectural layered icon container with specular top highlight,
 * concentric corner radius, and soft duotone depth for flagship feature & sector cards.
 */
export function IconWell({ as: Tag = 'div', children, size = 'md', tone = 'emerald', className = '', ...rest }) {
  return (
    <Tag
      aria-hidden="true"
      className={`relative inline-flex shrink-0 items-center justify-center transition-[border-color,box-shadow,transform] duration-200 ${WELL_SIZES[size] || WELL_SIZES.md} ${WELL_TONES[tone] || WELL_TONES.emerald} ${className}`.trim()}
      {...rest}
    >
      {children}
    </Tag>
  );
}

const STUDIO_ICON_SIZES = {
  xs: { box: 'h-8 w-8 rounded-[9px]', px: 32 },
  sm: { box: 'h-10 w-10 rounded-surface', px: 40 },
  md: { box: 'h-12 w-12 rounded-[14px]', px: 48 },
  lg: { box: 'h-16 w-16 rounded-surface', px: 64 },
};

/**
 * StudioIcon — Apple / Raycast-tier 3D obsidian, frosted emerald crystal & brushed champagne-gold
 * medallion icon backed by retina 256x256 WebP studio renders in `/icons/studio/`.
 */
export function StudioIcon({
  as: Tag = 'div',
  name,
  size = 'md',
  priority = false,
  className = '',
  ...rest
}) {
  const spec = STUDIO_ICON_SIZES[size] || STUDIO_ICON_SIZES.md;
  return (
    <Tag
      aria-hidden="true"
      className={`relative inline-flex shrink-0 overflow-hidden bg-bg-canvas ring-1 ring-inset ring-white/15 shadow-[0_1px_2px_rgba(0,0,0,0.28),0_10px_24px_-8px_rgba(7,19,13,0.52)] transition-[transform,box-shadow,ring-color] duration-200 group-hover:-translate-y-0.5 group-hover:scale-[1.03] group-hover:shadow-[0_2px_6px_rgba(0,0,0,0.32),0_14px_30px_-8px_rgba(16,80,48,0.48)] ${spec.box} ${className}`.trim()}
      {...rest}
    >
      <img
        src={`/icons/studio/${name}.webp`}
        alt=""
        width={spec.px}
        height={spec.px}
        loading={priority ? 'eager' : 'lazy'}
        decoding="async"
        className="h-full w-full object-cover select-none pointer-events-none"
      />
      <span
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 rounded-[inherit] shadow-[inset_0_1px_0_rgba(255,255,255,0.22),inset_0_-1px_0_rgba(0,0,0,0.45)]"
      />
    </Tag>
  );
}

// Curated Phosphor-backed component exports (tree-shakeable per route)
export const SolarArrowLeft = /*#__PURE__*/ createPathIcon(P_ArrowLeft_regular, 'SolarArrowLeft');
export const SolarArrowRight = /*#__PURE__*/ createPathIcon(P_ArrowRight_regular, 'SolarArrowRight');
export const SolarArrowUpRight = /*#__PURE__*/ createPathIcon(P_ArrowUpRight_regular, 'SolarArrowUpRight');
export const SolarChevronDown = /*#__PURE__*/ createPathIcon(P_CaretDown_bold, 'SolarChevronDown');
export const SolarChevronLeft = /*#__PURE__*/ createPathIcon(P_CaretLeft_bold, 'SolarChevronLeft');
export const SolarChevronRight = /*#__PURE__*/ createPathIcon(P_CaretRight_bold, 'SolarChevronRight');
export const SolarBell = /*#__PURE__*/ createPathIcon(P_Bell_duotone, 'SolarBell');
export const SolarBillList = /*#__PURE__*/ createPathIcon(P_Invoice_duotone, 'SolarBillList');
export const SolarBook = /*#__PURE__*/ createPathIcon(P_BookOpenText_duotone, 'SolarBook');
export const SolarCalculator = /*#__PURE__*/ createPathIcon(P_Calculator_duotone, 'SolarCalculator');
export const SolarCheckCircle = /*#__PURE__*/ createPathIcon(P_CheckCircle_duotone, 'SolarCheckCircle');
export const SolarCloseCircle = /*#__PURE__*/ createPathIcon(P_XCircle_regular, 'SolarCloseCircle');
export const SolarCopy = /*#__PURE__*/ createPathIcon(P_Copy_regular, 'SolarCopy');
export const SolarCpu = /*#__PURE__*/ createPathIcon(P_Cpu_duotone, 'SolarCpu');
export const SolarDanger = /*#__PURE__*/ createPathIcon(P_Warning_duotone, 'SolarDanger');
export const SolarDownload = /*#__PURE__*/ createPathIcon(P_DownloadSimple_regular, 'SolarDownload');
export const SolarFileCheck = /*#__PURE__*/ createPathIcon(P_FileMagnifyingGlass_duotone, 'SolarFileCheck');
export const SolarFingerprint = /*#__PURE__*/ createPathIcon(P_Fingerprint_duotone, 'SolarFingerprint');
export const SolarMenu = /*#__PURE__*/ createPathIcon(P_List_regular, 'SolarMenu');
export const SolarLayers = /*#__PURE__*/ createPathIcon(P_Stack_duotone, 'SolarLayers');
export const SolarMail = /*#__PURE__*/ createPathIcon(P_EnvelopeSimple_duotone, 'SolarMail');
export const SolarLogin = /*#__PURE__*/ createPathIcon(P_SignIn_regular, 'SolarLogin');
export const SolarSearch = /*#__PURE__*/ createPathIcon(P_MagnifyingGlass_regular, 'SolarSearch');
export const SolarMapPoint = /*#__PURE__*/ createPathIcon(P_MapPin_duotone, 'SolarMapPoint');
export const SolarMonitor = /*#__PURE__*/ createPathIcon(P_Monitor_duotone, 'SolarMonitor');
export const SolarMoon = /*#__PURE__*/ createPathIcon(P_MoonStars_duotone, 'SolarMoon');
export const SolarPen = /*#__PURE__*/ createPathIcon(P_NotePencil_duotone, 'SolarPen');
export const SolarShieldCheck = /*#__PURE__*/ createPathIcon(P_ShieldCheck_duotone, 'SolarShieldCheck');
export const SolarShieldWarning = /*#__PURE__*/ createPathIcon(P_ShieldWarning_duotone, 'SolarShieldWarning');
export const SolarExternalLink = /*#__PURE__*/ createPathIcon(P_ArrowSquareOut_regular, 'SolarExternalLink');
export const SolarSun = /*#__PURE__*/ createPathIcon(P_Sun_duotone, 'SolarSun');
export const SolarUsers = /*#__PURE__*/ createPathIcon(P_UsersThree_duotone, 'SolarUsers');

export default PremiumIcon;
