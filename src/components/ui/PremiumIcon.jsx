'use client';

import React, { useEffect, useState } from 'react';
import { PhosphorSvg, createPathIcon } from './iconRenderer';
import { NAV_ICON_NODES } from './phosphorNavPaths.generated';
import {
  P_Archive_duotone,
  P_ArrowLeft_regular,
  P_ArrowRight_regular,
  P_ArrowSquareOut_regular,
  P_ArrowUpRight_regular,
  P_ArrowUp_regular,
  P_Bell_duotone,
  P_BookOpenText_duotone,
  P_BuildingOffice_duotone,
  P_Bus_duotone,
  P_Calculator_duotone,
  P_Camera_duotone,
  P_CaretDown_bold,
  P_CaretLeft_bold,
  P_CaretRight_bold,
  P_Certificate_duotone,
  P_ChartBar_duotone,
  P_ChartLineUp_duotone,
  P_CheckCircle_duotone,
  P_ClipboardText_duotone,
  P_Clock_duotone,
  P_Code_duotone,
  P_Copy_regular,
  P_Cpu_duotone,
  P_CreditCard_duotone,
  P_Database_duotone,
  P_DownloadSimple_regular,
  P_EnvelopeSimple_duotone,
  P_Factory_duotone,
  P_FileCode_duotone,
  P_FileMagnifyingGlass_duotone,
  P_FilePlus_duotone,
  P_FileText_duotone,
  P_Fingerprint_duotone,
  P_FolderPlus_duotone,
  P_GlobeHemisphereEast_duotone,
  P_Globe_duotone,
  P_GraduationCap_duotone,
  P_House_duotone,
  P_Invoice_duotone,
  P_Leaf_duotone,
  P_ListChecks_duotone,
  P_List_regular,
  P_MagnifyingGlass_regular,
  P_MapPinArea_duotone,
  P_MapPin_duotone,
  P_MinusCircle_regular,
  P_Monitor_duotone,
  P_MoonStars_duotone,
  P_MopedFront_duotone,
  P_NotePencil_duotone,
  P_Notebook_duotone,
  P_Planet_duotone,
  P_PlusCircle_regular,
  P_Pulse_duotone,
  P_Receipt_duotone,
  P_Recycle_duotone,
  P_SealCheck_duotone,
  P_ShieldCheck_duotone,
  P_ShieldWarning_duotone,
  P_Shield_duotone,
  P_ShoppingBag_duotone,
  P_ShoppingCart_duotone,
  P_SignIn_regular,
  P_SignOut_regular,
  P_SlidersHorizontal_regular,
  P_Sparkle_duotone,
  P_Stack_duotone,
  P_SteeringWheel_duotone,
  P_Sun_duotone,
  P_TShirt_duotone,
  P_Table_duotone,
  P_Tree_duotone,
  P_Truck_duotone,
  P_UsersThree_duotone,
  P_Vault_duotone,
  P_Wallet_duotone,
  P_Warning_duotone,
  P_Waves_duotone,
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
  md: 'h-11 w-11 rounded-xl',
  lg: 'h-14 w-14 rounded-2xl',
};

const WELL_TONES = {
  emerald:
    'border border-border-strong/65 bg-gradient-to-b from-bg-surface via-bg-surface to-accent-muted/22 text-fg-accent shadow-[inset_0_1px_0_rgba(255,255,255,0.9),0_1px_2px_rgba(8,15,11,0.05),0_6px_14px_-6px_rgba(23,77,49,0.14)] dark:border-border-strong/80 dark:from-bg-elevated dark:via-bg-surface dark:to-bg-canvas dark:text-fg-accent dark:shadow-[inset_0_1px_0_rgba(255,255,255,0.10),0_8px_20px_-6px_rgba(0,0,0,0.65)] group-hover:border-accent/55 group-hover:shadow-[inset_0_1px_0_rgba(255,255,255,0.95),0_8px_18px_-6px_rgba(23,77,49,0.2)] dark:group-hover:border-accent/45',
  neutral:
    'border border-border-subtle bg-gradient-to-b from-bg-surface to-bg-muted/70 text-fg-primary shadow-[inset_0_1px_0_rgba(255,255,255,0.8),0_1px_2px_rgba(8,15,11,0.05)] dark:border-border-subtle dark:from-bg-elevated/80 dark:to-bg-surface/60 dark:text-fg-primary dark:shadow-[inset_0_1px_0_rgba(255,255,255,0.08)] group-hover:border-border-strong',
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
  sm: { box: 'h-10 w-10 rounded-xl', px: 40 },
  md: { box: 'h-12 w-12 rounded-[14px]', px: 48 },
  lg: { box: 'h-16 w-16 rounded-2xl', px: 64 },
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
export const SolarAddCircle = /*#__PURE__*/ createPathIcon(P_PlusCircle_regular, 'SolarAddCircle');
export const SolarMinusCircle = /*#__PURE__*/ createPathIcon(P_MinusCircle_regular, 'SolarMinusCircle');
export const SolarFolderAdd = /*#__PURE__*/ createPathIcon(P_FolderPlus_duotone, 'SolarFolderAdd');
export const SolarArrowLeft = /*#__PURE__*/ createPathIcon(P_ArrowLeft_regular, 'SolarArrowLeft');
export const SolarArrowRight = /*#__PURE__*/ createPathIcon(P_ArrowRight_regular, 'SolarArrowRight');
export const SolarArrowUp = /*#__PURE__*/ createPathIcon(P_ArrowUp_regular, 'SolarArrowUp');
export const SolarArrowUpRight = /*#__PURE__*/ createPathIcon(P_ArrowUpRight_regular, 'SolarArrowUpRight');
export const SolarChevronDown = /*#__PURE__*/ createPathIcon(P_CaretDown_bold, 'SolarChevronDown');
export const SolarChevronLeft = /*#__PURE__*/ createPathIcon(P_CaretLeft_bold, 'SolarChevronLeft');
export const SolarChevronRight = /*#__PURE__*/ createPathIcon(P_CaretRight_bold, 'SolarChevronRight');
export const SolarBag = /*#__PURE__*/ createPathIcon(P_ShoppingBag_duotone, 'SolarBag');
export const SolarBell = /*#__PURE__*/ createPathIcon(P_Bell_duotone, 'SolarBell');
export const SolarBillCheck = /*#__PURE__*/ createPathIcon(P_Receipt_duotone, 'SolarBillCheck');
export const SolarBillList = /*#__PURE__*/ createPathIcon(P_Invoice_duotone, 'SolarBillList');
export const SolarBook = /*#__PURE__*/ createPathIcon(P_BookOpenText_duotone, 'SolarBook');
export const SolarBuildings = /*#__PURE__*/ createPathIcon(P_BuildingOffice_duotone, 'SolarBuildings');
export const SolarBus = /*#__PURE__*/ createPathIcon(P_Bus_duotone, 'SolarBus');
export const SolarCalculator = /*#__PURE__*/ createPathIcon(P_Calculator_duotone, 'SolarCalculator');
export const SolarCamera = /*#__PURE__*/ createPathIcon(P_Camera_duotone, 'SolarCamera');
export const SolarCard = /*#__PURE__*/ createPathIcon(P_CreditCard_duotone, 'SolarCard');
export const SolarCart = /*#__PURE__*/ createPathIcon(P_ShoppingCart_duotone, 'SolarCart');
export const SolarCertificate = /*#__PURE__*/ createPathIcon(P_Certificate_duotone, 'SolarCertificate');
export const SolarChart = /*#__PURE__*/ createPathIcon(P_ChartBar_duotone, 'SolarChart');
export const SolarChartSquare = /*#__PURE__*/ createPathIcon(P_ChartBar_duotone, 'SolarChartSquare');
export const SolarCheckCircle = /*#__PURE__*/ createPathIcon(P_CheckCircle_duotone, 'SolarCheckCircle');
export const SolarChecklist = /*#__PURE__*/ createPathIcon(P_ListChecks_duotone, 'SolarChecklist');
export const SolarClipboardCheck = /*#__PURE__*/ createPathIcon(P_ClipboardText_duotone, 'SolarClipboardCheck');
export const SolarClipboardList = /*#__PURE__*/ createPathIcon(P_ClipboardText_duotone, 'SolarClipboardList');
export const SolarClock = /*#__PURE__*/ createPathIcon(P_Clock_duotone, 'SolarClock');
export const SolarCloseCircle = /*#__PURE__*/ createPathIcon(P_XCircle_regular, 'SolarCloseCircle');
export const SolarCode = /*#__PURE__*/ createPathIcon(P_Code_duotone, 'SolarCode');
export const SolarCopy = /*#__PURE__*/ createPathIcon(P_Copy_regular, 'SolarCopy');
export const SolarCpu = /*#__PURE__*/ createPathIcon(P_Cpu_duotone, 'SolarCpu');
export const SolarDanger = /*#__PURE__*/ createPathIcon(P_Warning_duotone, 'SolarDanger');
export const SolarDatabase = /*#__PURE__*/ createPathIcon(P_Database_duotone, 'SolarDatabase');
export const SolarDocumentAdd = /*#__PURE__*/ createPathIcon(P_FilePlus_duotone, 'SolarDocumentAdd');
export const SolarDocumentText = /*#__PURE__*/ createPathIcon(P_FileText_duotone, 'SolarDocumentText');
export const SolarDownload = /*#__PURE__*/ createPathIcon(P_DownloadSimple_regular, 'SolarDownload');
export const SolarEarth = /*#__PURE__*/ createPathIcon(P_GlobeHemisphereEast_duotone, 'SolarEarth');
export const SolarFactory = /*#__PURE__*/ createPathIcon(P_Factory_duotone, 'SolarFactory');
export const SolarFileCheck = /*#__PURE__*/ createPathIcon(P_FileMagnifyingGlass_duotone, 'SolarFileCheck');
export const SolarFileCode = /*#__PURE__*/ createPathIcon(P_FileCode_duotone, 'SolarFileCode');
export const SolarFingerprint = /*#__PURE__*/ createPathIcon(P_Fingerprint_duotone, 'SolarFingerprint');
export const SolarGlobe = /*#__PURE__*/ createPathIcon(P_Globe_duotone, 'SolarGlobe');
export const SolarTrendingUp = /*#__PURE__*/ createPathIcon(P_ChartLineUp_duotone, 'SolarTrendingUp');
export const SolarMenu = /*#__PURE__*/ createPathIcon(P_List_regular, 'SolarMenu');
export const SolarHome = /*#__PURE__*/ createPathIcon(P_House_duotone, 'SolarHome');
export const SolarInbox = /*#__PURE__*/ createPathIcon(P_Archive_duotone, 'SolarInbox');
export const SolarLayers = /*#__PURE__*/ createPathIcon(P_Stack_duotone, 'SolarLayers');
export const SolarLeaf = /*#__PURE__*/ createPathIcon(P_Leaf_duotone, 'SolarLeaf');
export const SolarMail = /*#__PURE__*/ createPathIcon(P_EnvelopeSimple_duotone, 'SolarMail');
export const SolarLogin = /*#__PURE__*/ createPathIcon(P_SignIn_regular, 'SolarLogin');
export const SolarLogout = /*#__PURE__*/ createPathIcon(P_SignOut_regular, 'SolarLogout');
export const SolarSearch = /*#__PURE__*/ createPathIcon(P_MagnifyingGlass_regular, 'SolarSearch');
export const SolarMapPoint = /*#__PURE__*/ createPathIcon(P_MapPin_duotone, 'SolarMapPoint');
export const SolarMapWave = /*#__PURE__*/ createPathIcon(P_MapPinArea_duotone, 'SolarMapWave');
export const SolarMonitor = /*#__PURE__*/ createPathIcon(P_Monitor_duotone, 'SolarMonitor');
export const SolarMoon = /*#__PURE__*/ createPathIcon(P_MoonStars_duotone, 'SolarMoon');
export const SolarMoped = /*#__PURE__*/ createPathIcon(P_MopedFront_duotone, 'SolarMoped');
export const SolarNotebook = /*#__PURE__*/ createPathIcon(P_Notebook_duotone, 'SolarNotebook');
export const SolarPen = /*#__PURE__*/ createPathIcon(P_NotePencil_duotone, 'SolarPen');
export const SolarPulse = /*#__PURE__*/ createPathIcon(P_Pulse_duotone, 'SolarPulse');
export const SolarRecycle = /*#__PURE__*/ createPathIcon(P_Recycle_duotone, 'SolarRecycle');
export const SolarSatellite = /*#__PURE__*/ createPathIcon(P_Planet_duotone, 'SolarSatellite');
export const SolarShield = /*#__PURE__*/ createPathIcon(P_Shield_duotone, 'SolarShield');
export const SolarShieldCheck = /*#__PURE__*/ createPathIcon(P_ShieldCheck_duotone, 'SolarShieldCheck');
export const SolarShieldWarning = /*#__PURE__*/ createPathIcon(P_ShieldWarning_duotone, 'SolarShieldWarning');
export const SolarAcademic = /*#__PURE__*/ createPathIcon(P_GraduationCap_duotone, 'SolarAcademic');
export const SolarExternalLink = /*#__PURE__*/ createPathIcon(P_ArrowSquareOut_regular, 'SolarExternalLink');
export const SolarSparkles = /*#__PURE__*/ createPathIcon(P_Sparkle_duotone, 'SolarSparkles');
export const SolarSteeringWheel = /*#__PURE__*/ createPathIcon(P_SteeringWheel_duotone, 'SolarSteeringWheel');
export const SolarSun = /*#__PURE__*/ createPathIcon(P_Sun_duotone, 'SolarSun');
export const SolarShirt = /*#__PURE__*/ createPathIcon(P_TShirt_duotone, 'SolarShirt');
export const SolarTable = /*#__PURE__*/ createPathIcon(P_Table_duotone, 'SolarTable');
export const SolarTree = /*#__PURE__*/ createPathIcon(P_Tree_duotone, 'SolarTree');
export const SolarTruck = /*#__PURE__*/ createPathIcon(P_Truck_duotone, 'SolarTruck');
export const SolarTuning = /*#__PURE__*/ createPathIcon(P_SlidersHorizontal_regular, 'SolarTuning');
export const SolarUsers = /*#__PURE__*/ createPathIcon(P_UsersThree_duotone, 'SolarUsers');
export const SolarVault = /*#__PURE__*/ createPathIcon(P_Vault_duotone, 'SolarVault');
export const SolarVerified = /*#__PURE__*/ createPathIcon(P_SealCheck_duotone, 'SolarVerified');
export const SolarWallet = /*#__PURE__*/ createPathIcon(P_Wallet_duotone, 'SolarWallet');
export const SolarWater = /*#__PURE__*/ createPathIcon(P_Waves_duotone, 'SolarWater');

export default PremiumIcon;
