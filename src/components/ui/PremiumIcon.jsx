'use client';

import React from 'react';
import { Icon } from '@iconify/react';
import { SOLAR_ICONS } from './solarIcons.generated';

/**
 * PremiumIcon — renders official Solar Bold Duotone icons (480 Design) offline
 * via @iconify/react with zero external CDN requests and zero hand-drawn SVG paths.
 */
export function PremiumIcon({
  name,
  size,
  strokeWidth: _strokeWidth,
  absoluteStrokeWidth: _absoluteStrokeWidth,
  className = '',
  ...rest
}) {
  const iconData = SOLAR_ICONS[name];
  if (!iconData) return null;
  const dim = size != null ? size : '1em';
  return (
    <Icon
      icon={iconData}
      width={dim}
      height={dim}
      aria-hidden={rest['aria-label'] ? undefined : true}
      className={`shrink-0 ${className}`.trim()}
      {...rest}
    />
  );
}

/**
 * Factory returning a drop-in React icon component compatible with standard
 * icon props (`size`, `className`, `aria-hidden`, etc.).
 */
export function createPremiumIcon(solarName, displayName) {
  function BoundSolarIcon({
    size,
    strokeWidth: _strokeWidth,
    absoluteStrokeWidth: _absoluteStrokeWidth,
    className = '',
    ...rest
  }) {
    return <PremiumIcon name={solarName} size={size} className={className} {...rest} />;
  }
  BoundSolarIcon.displayName = displayName || `Solar(${solarName})`;
  return BoundSolarIcon;
}

// Curated Solar Bold Duotone component exports (cohesive 480 Design duotone set)
export const SolarAddCircle = createPremiumIcon('add-circle-bold-duotone', 'SolarAddCircle');
export const SolarMinusCircle = createPremiumIcon('minus-circle-bold-duotone', 'SolarMinusCircle');
export const SolarFolderAdd = createPremiumIcon('add-folder-bold-duotone', 'SolarFolderAdd');
export const SolarArrowLeft = createPremiumIcon('arrow-left-bold-duotone', 'SolarArrowLeft');
export const SolarArrowRight = createPremiumIcon('arrow-right-bold-duotone', 'SolarArrowRight');
export const SolarArrowUp = createPremiumIcon('arrow-up-bold-duotone', 'SolarArrowUp');
export const SolarArrowUpRight = createPremiumIcon('arrow-right-up-bold-duotone', 'SolarArrowUpRight');
export const SolarChevronDown = createPremiumIcon('alt-arrow-down-bold-duotone', 'SolarChevronDown');
export const SolarChevronLeft = createPremiumIcon('alt-arrow-left-bold-duotone', 'SolarChevronLeft');
export const SolarChevronRight = createPremiumIcon('alt-arrow-right-bold-duotone', 'SolarChevronRight');
export const SolarBag = createPremiumIcon('bag-4-bold-duotone', 'SolarBag');
export const SolarBell = createPremiumIcon('bell-bing-bold-duotone', 'SolarBell');
export const SolarBillCheck = createPremiumIcon('bill-check-bold-duotone', 'SolarBillCheck');
export const SolarBillList = createPremiumIcon('bill-list-bold-duotone', 'SolarBillList');
export const SolarBook = createPremiumIcon('book-2-bold-duotone', 'SolarBook');
export const SolarBuildings = createPremiumIcon('buildings-2-bold-duotone', 'SolarBuildings');
export const SolarBus = createPremiumIcon('bus-bold-duotone', 'SolarBus');
export const SolarCalculator = createPremiumIcon('calculator-bold-duotone', 'SolarCalculator');
export const SolarCamera = createPremiumIcon('camera-bold-duotone', 'SolarCamera');
export const SolarCard = createPremiumIcon('card-2-bold-duotone', 'SolarCard');
export const SolarCart = createPremiumIcon('cart-large-2-bold-duotone', 'SolarCart');
export const SolarChart = createPremiumIcon('chart-2-bold-duotone', 'SolarChart');
export const SolarChartSquare = createPremiumIcon('chart-square-bold-duotone', 'SolarChartSquare');
export const SolarCheckCircle = createPremiumIcon('check-circle-bold-duotone', 'SolarCheckCircle');
export const SolarChecklist = createPremiumIcon('checklist-minimalistic-bold-duotone', 'SolarChecklist');
export const SolarClipboardCheck = createPremiumIcon('clipboard-check-bold-duotone', 'SolarClipboardCheck');
export const SolarClipboardList = createPremiumIcon('clipboard-list-bold-duotone', 'SolarClipboardList');
export const SolarClock = createPremiumIcon('clock-circle-bold-duotone', 'SolarClock');
export const SolarCloseCircle = createPremiumIcon('close-circle-bold-duotone', 'SolarCloseCircle');
export const SolarCode = createPremiumIcon('code-2-bold-duotone', 'SolarCode');
export const SolarCopy = createPremiumIcon('copy-bold-duotone', 'SolarCopy');
export const SolarCpu = createPremiumIcon('cpu-bolt-bold-duotone', 'SolarCpu');
export const SolarDanger = createPremiumIcon('danger-triangle-bold-duotone', 'SolarDanger');
export const SolarDatabase = createPremiumIcon('database-bold-duotone', 'SolarDatabase');
export const SolarDocumentAdd = createPremiumIcon('document-add-bold-duotone', 'SolarDocumentAdd');
export const SolarDocumentText = createPremiumIcon('document-text-bold-duotone', 'SolarDocumentText');
export const SolarDownload = createPremiumIcon('download-minimalistic-bold-duotone', 'SolarDownload');
export const SolarEarth = createPremiumIcon('earth-bold-duotone', 'SolarEarth');
export const SolarFactory = createPremiumIcon('factory-bold-duotone', 'SolarFactory');
export const SolarFileCheck = createPremiumIcon('file-check-bold-duotone', 'SolarFileCheck');
export const SolarFileCode = createPremiumIcon('file-code-bold-duotone', 'SolarFileCode');
export const SolarFingerprint = createPremiumIcon('fingerprint-bold-duotone', 'SolarFingerprint');
export const SolarGlobe = createPremiumIcon('globe-bold-duotone', 'SolarGlobe');
export const SolarTrendingUp = createPremiumIcon('graph-new-up-bold-duotone', 'SolarTrendingUp');
export const SolarMenu = createPremiumIcon('hamburger-menu-bold-duotone', 'SolarMenu');
export const SolarHome = createPremiumIcon('home-2-bold-duotone', 'SolarHome');
export const SolarInbox = createPremiumIcon('inbox-archive-bold-duotone', 'SolarInbox');
export const SolarLayers = createPremiumIcon('layers-bold-duotone', 'SolarLayers');
export const SolarLeaf = createPremiumIcon('leaf-bold-duotone', 'SolarLeaf');
export const SolarMail = createPremiumIcon('letter-bold-duotone', 'SolarMail');
export const SolarLogin = createPremiumIcon('login-3-bold-duotone', 'SolarLogin');
export const SolarLogout = createPremiumIcon('logout-3-bold-duotone', 'SolarLogout');
export const SolarSearch = createPremiumIcon('magnifer-bold-duotone', 'SolarSearch');
export const SolarMapPoint = createPremiumIcon('map-point-bold-duotone', 'SolarMapPoint');
export const SolarMapWave = createPremiumIcon('map-point-wave-bold-duotone', 'SolarMapWave');
export const SolarMonitor = createPremiumIcon('monitor-bold-duotone', 'SolarMonitor');
export const SolarMoon = createPremiumIcon('moon-stars-bold-duotone', 'SolarMoon');
export const SolarNotebook = createPremiumIcon('notebook-bold-duotone', 'SolarNotebook');
export const SolarPen = createPremiumIcon('pen-new-square-bold-duotone', 'SolarPen');
export const SolarPulse = createPremiumIcon('pulse-2-bold-duotone', 'SolarPulse');
export const SolarRecycle = createPremiumIcon('refresh-circle-bold-duotone', 'SolarRecycle');
export const SolarSatellite = createPremiumIcon('satellite-bold-duotone', 'SolarSatellite');
export const SolarShield = createPremiumIcon('shield-bold-duotone', 'SolarShield');
export const SolarShieldCheck = createPremiumIcon('shield-check-bold-duotone', 'SolarShieldCheck');
export const SolarShieldWarning = createPremiumIcon('shield-warning-bold-duotone', 'SolarShieldWarning');
export const SolarAcademic = createPremiumIcon('square-academic-cap-bold-duotone', 'SolarAcademic');
export const SolarExternalLink = createPremiumIcon('square-arrow-right-up-bold-duotone', 'SolarExternalLink');
export const SolarSparkles = createPremiumIcon('stars-minimalistic-bold-duotone', 'SolarSparkles');
export const SolarSun = createPremiumIcon('sun-2-bold-duotone', 'SolarSun');
export const SolarShirt = createPremiumIcon('t-shirt-bold-duotone', 'SolarShirt');
export const SolarTable = createPremiumIcon('table-bold-duotone', 'SolarTable');
export const SolarTree = createPremiumIcon('tree-bold-duotone', 'SolarTree');
export const SolarTruck = createPremiumIcon('truck-bold-duotone', 'SolarTruck');
export const SolarTuning = createPremiumIcon('tuning-2-bold-duotone', 'SolarTuning');
export const SolarUsers = createPremiumIcon('users-group-rounded-bold-duotone', 'SolarUsers');
export const SolarVerified = createPremiumIcon('verified-check-bold-duotone', 'SolarVerified');
export const SolarWallet = createPremiumIcon('wallet-money-bold-duotone', 'SolarWallet');
export const SolarWater = createPremiumIcon('water-sun-bold-duotone', 'SolarWater');

export default PremiumIcon;

