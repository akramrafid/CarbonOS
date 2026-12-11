import React from 'react';
import {
  AirplaneTilt,
  Archive,
  ArrowCounterClockwise,
  ArrowDownRight,
  ArrowLeft,
  ArrowRight,
  ArrowsClockwise,
  ArrowsOutSimple,
  ArrowSquareOut,
  ArrowUp,
  ArrowUpRight,
  Bank,
  Bell,
  BookOpenText,
  Broadcast,
  BuildingOffice,
  Buildings,
  Bus,
  Calculator,
  CalendarBlank,
  Camera,
  CaretDown,
  CaretLeft,
  CaretRight,
  CaretUp,
  CarProfile,
  Certificate,
  ChartBar,
  ChartBarHorizontal,
  ChartLineDown,
  ChartLineUp,
  ChartPieSlice,
  ChatCircleDots,
  Check,
  CheckCircle,
  CircleNotch,
  ClipboardText,
  Clock,
  ClockCounterClockwise,
  CloudRain,
  Code,
  Coins,
  Columns,
  Compass,
  Copy,
  Cpu,
  CreditCard,
  Crosshair,
  CurrencyDollar,
  Database,
  DeviceMobile,
  DotsThree,
  DownloadSimple,
  Drop,
  EnvelopeSimple,
  Eye,
  EyeSlash,
  Factory,
  FileArrowUp,
  FileCode,
  FileMagnifyingGlass,
  FilePlus,
  FileText,
  FileXls,
  FilmSlate,
  Fingerprint,
  Flame,
  Flask,
  FloppyDisk,
  FlowerLotus,
  FolderPlus,
  ForkKnife,
  Funnel,
  Gauge,
  GearSix,
  GitBranch,
  Globe,
  GlobeHemisphereEast,
  GraduationCap,
  HardDrives,
  Heartbeat,
  House,
  Info,
  Invoice,
  Key,
  Leaf,
  Lightbulb,
  Lightning,
  List,
  ListChecks,
  LockKey,
  LockKeyOpen,
  MagnifyingGlass,
  MapPin,
  MapPinArea,
  MapTrifold,
  Medal,
  Minus,
  MinusCircle,
  Monitor,
  MoonStars,
  MopedFront,
  Mountains,
  NavigationArrow,
  Notebook,
  NotePencil,
  Package,
  PaperPlaneTilt,
  PauseCircle,
  PenNib,
  Planet,
  Plant,
  PlayCircle,
  Plus,
  PlusCircle,
  Printer,
  Pulse,
  QrCode,
  Question,
  Quotes,
  Radio,
  Receipt,
  Recycle,
  Scales,
  SealCheck,
  ShareNetwork,
  Shield,
  ShieldCheck,
  ShieldWarning,
  ShoppingBag,
  ShoppingCart,
  SignIn,
  SignOut,
  SlidersHorizontal,
  Sparkle,
  SpeakerHigh,
  SpeakerSlash,
  SquaresFour,
  Stack,
  SteeringWheel,
  Sun,
  SunDim,
  Table,
  Target,
  TerminalWindow,
  TestTube,
  Thermometer,
  ThermometerHot,
  Trash,
  Tray,
  Tree,
  Truck,
  TShirt,
  UploadSimple,
  User,
  UserCheck,
  UsersThree,
  Vault,
  Wallet,
  Warning,
  WarningCircle,
  WarningOctagon,
  Waves,
  WifiHigh,
  WifiSlash,
  Wind,
  X,
  XCircle,
} from '@phosphor-icons/react/dist/ssr';

/**
 * Curated Phosphor icon registry (`[Component, defaultWeight]`).
 * - Domain, feature, sidebar, and metric icons use `duotone`: razor-crisp 1.5px architectural
 *   strokes paired with a delicate 20% inner tinted glass wash (Watershed / Linear / Stripe feel).
 * - Directional arrows, chevrons, close/add/search micro-controls use `regular`: crisp optical
 *   hairline geometry with zero chunky filled blobs.
 */
export const PHOSPHOR_REGISTRY = {
  // Micro UI chrome & navigation controls (crisp hairline regular weight)
  'add-bold-duotone': [Plus, 'regular'],
  'alt-arrow-down-bold-duotone': [CaretDown, 'bold'],
  'alt-arrow-left-bold-duotone': [CaretLeft, 'bold'],
  'alt-arrow-right-bold-duotone': [CaretRight, 'bold'],
  'alt-arrow-up-bold-duotone': [CaretUp, 'bold'],
  'arrow-left-bold-duotone': [ArrowLeft, 'regular'],
  'arrow-right-bold-duotone': [ArrowRight, 'regular'],
  'arrow-right-down-bold-duotone': [ArrowDownRight, 'regular'],
  'arrow-right-up-bold-duotone': [ArrowUpRight, 'regular'],
  'arrow-up-bold-duotone': [ArrowUp, 'regular'],
  'check-bold-duotone': [Check, 'bold'],
  'close-bold-duotone': [X, 'regular'],
  'copy-bold-duotone': [Copy, 'regular'],
  'download-minimalistic-bold-duotone': [DownloadSimple, 'regular'],
  'filter-bold-duotone': [Funnel, 'regular'],
  'hamburger-menu-bold-duotone': [List, 'regular'],
  'list-bold-duotone': [List, 'regular'],
  'loader-bold-duotone': [CircleNotch, 'bold'],
  'login-3-bold-duotone': [SignIn, 'regular'],
  'logout-3-bold-duotone': [SignOut, 'regular'],
  'magnifer-bold-duotone': [MagnifyingGlass, 'regular'],
  'maximize-square-2-bold-duotone': [ArrowsOutSimple, 'regular'],
  'menu-dots-bold-duotone': [DotsThree, 'bold'],
  'minus-bold-duotone': [Minus, 'regular'],
  'refresh-bold-duotone': [ArrowsClockwise, 'regular'],
  'restart-bold-duotone': [ArrowCounterClockwise, 'regular'],
  'share-circle-bold-duotone': [ShareNetwork, 'duotone'],
  'square-arrow-right-up-bold-duotone': [ArrowSquareOut, 'regular'],
  'tuning-2-bold-duotone': [SlidersHorizontal, 'regular'],
  'upload-minimalistic-bold-duotone': [UploadSimple, 'regular'],

  // Domain, climate, accounting, governance & workspace icons (precision duotone)
  'add-circle-bold-duotone': [PlusCircle, 'duotone'],
  'add-folder-bold-duotone': [FolderPlus, 'duotone'],
  'bag-4-bold-duotone': [ShoppingBag, 'duotone'],
  'bank-bold-duotone': [Bank, 'duotone'],
  'bell-bing-bold-duotone': [Bell, 'duotone'],
  'bill-check-bold-duotone': [Receipt, 'duotone'],
  'bill-list-bold-duotone': [Invoice, 'duotone'],
  'bolt-bold-duotone': [Lightning, 'duotone'],
  'book-2-bold-duotone': [BookOpenText, 'duotone'],
  'box-bold-duotone': [Package, 'duotone'],
  'buildings-2-bold-duotone': [BuildingOffice, 'duotone'],
  'buildings-3-bold-duotone': [Buildings, 'duotone'],
  'bus-bold-duotone': [Bus, 'duotone'],
  'calculator-bold-duotone': [Calculator, 'duotone'],
  'calendar-bold-duotone': [CalendarBlank, 'duotone'],
  'camera-bold-duotone': [Camera, 'duotone'],
  'car-bold-duotone': [CarProfile, 'duotone'],
  'card-2-bold-duotone': [CreditCard, 'duotone'],
  'cart-large-2-bold-duotone': [ShoppingCart, 'duotone'],
  'certificate-duotone': [Certificate, 'duotone'],
  'chart-2-bold-duotone': [ChartBar, 'duotone'],
  'chart-bold-duotone': [ChartBarHorizontal, 'duotone'],
  'chart-square-bold-duotone': [ChartBar, 'duotone'],
  'chat-round-plus-bold-duotone': [ChatCircleDots, 'duotone'],
  'check-circle-bold-duotone': [CheckCircle, 'duotone'],
  'checklist-minimalistic-bold-duotone': [ListChecks, 'duotone'],
  'clapperboard-bold-duotone': [FilmSlate, 'duotone'],
  'clipboard-check-bold-duotone': [ClipboardText, 'duotone'],
  'clipboard-list-bold-duotone': [ClipboardText, 'duotone'],
  'clock-circle-bold-duotone': [Clock, 'duotone'],
  'close-circle-bold-duotone': [XCircle, 'duotone'],
  'cloud-rain-bold-duotone': [CloudRain, 'duotone'],
  'code-2-bold-duotone': [Code, 'duotone'],
  'coins-bold-duotone': [Coins, 'duotone'],
  'columns-2-bold-duotone': [Columns, 'duotone'],
  'compass-bold-duotone': [Compass, 'duotone'],
  'cpu-bolt-bold-duotone': [Cpu, 'duotone'],
  'danger-circle-bold-duotone': [WarningCircle, 'duotone'],
  'danger-square-bold-duotone': [WarningOctagon, 'duotone'],
  'danger-triangle-bold-duotone': [Warning, 'duotone'],
  'database-bold-duotone': [Database, 'duotone'],
  'delivery-bold-duotone': [Truck, 'duotone'],
  'diskette-bold-duotone': [FloppyDisk, 'duotone'],
  'document-add-bold-duotone': [FilePlus, 'duotone'],
  'document-text-bold-duotone': [FileText, 'duotone'],
  'dollar-minimalistic-bold-duotone': [CurrencyDollar, 'duotone'],
  'earth-bold-duotone': [GlobeHemisphereEast, 'duotone'],
  'eye-bold-duotone': [Eye, 'duotone'],
  'eye-closed-bold-duotone': [EyeSlash, 'duotone'],
  'factory-bold-duotone': [Factory, 'duotone'],
  'file-check-bold-duotone': [FileMagnifyingGlass, 'duotone'],
  'file-code-bold-duotone': [FileCode, 'duotone'],
  'file-pen-bold-duotone': [NotePencil, 'duotone'],
  'file-spreadsheet-bold-duotone': [FileXls, 'duotone'],
  'fingerprint-bold-duotone': [Fingerprint, 'duotone'],
  'fire-bold-duotone': [Flame, 'duotone'],
  'flask-bold-duotone': [Flask, 'duotone'],
  'flower-bold-duotone': [FlowerLotus, 'duotone'],
  'fork-knife-bold-duotone': [ForkKnife, 'duotone'],
  'git-branch-bold-duotone': [GitBranch, 'duotone'],
  'globe-bold-duotone': [Globe, 'duotone'],
  'gps-bold-duotone': [Crosshair, 'duotone'],
  'graph-down-new-bold-duotone': [ChartLineDown, 'duotone'],
  'graph-new-up-bold-duotone': [ChartLineUp, 'duotone'],
  'grid-2x2-bold-duotone': [SquaresFour, 'duotone'],
  'heart-pulse-bold-duotone': [Heartbeat, 'duotone'],
  'history-bold-duotone': [ClockCounterClockwise, 'duotone'],
  'home-2-bold-duotone': [House, 'duotone'],
  'inbox-archive-bold-duotone': [Archive, 'duotone'],
  'inbox-line-bold-duotone': [Tray, 'duotone'],
  'info-circle-bold-duotone': [Info, 'duotone'],
  'justice-scale-bold-duotone': [Scales, 'duotone'],
  'key-bold-duotone': [Key, 'duotone'],
  'key-minimalistic-2-bold-duotone': [Key, 'duotone'],
  'layers-bold-duotone': [Stack, 'duotone'],
  'leaf-bold-duotone': [Leaf, 'duotone'],
  'letter-bold-duotone': [EnvelopeSimple, 'duotone'],
  'lightbulb-bolt-bold-duotone': [Lightbulb, 'duotone'],
  'lock-keyhole-bold-duotone': [LockKey, 'duotone'],
  'lock-keyhole-unlocked-bold-duotone': [LockKeyOpen, 'duotone'],
  'map-bold-duotone': [MapTrifold, 'duotone'],
  'map-point-bold-duotone': [MapPin, 'duotone'],
  'map-point-wave-bold-duotone': [MapPinArea, 'duotone'],
  'medal-ribbon-star-bold-duotone': [Medal, 'duotone'],
  'minus-circle-bold-duotone': [MinusCircle, 'duotone'],
  'monitor-bold-duotone': [Monitor, 'duotone'],
  'moon-stars-bold-duotone': [MoonStars, 'duotone'],
  'moped-duotone': [MopedFront, 'duotone'],
  'mountains-bold-duotone': [Mountains, 'duotone'],
  'notebook-bold-duotone': [Notebook, 'duotone'],
  'pause-circle-bold-duotone': [PauseCircle, 'duotone'],
  'pen-2-bold-duotone': [PenNib, 'duotone'],
  'pen-new-square-bold-duotone': [NotePencil, 'duotone'],
  'pie-chart-2-bold-duotone': [ChartPieSlice, 'duotone'],
  'plain-bold-duotone': [PaperPlaneTilt, 'duotone'],
  'plane-bold-duotone': [AirplaneTilt, 'duotone'],
  'play-circle-bold-duotone': [PlayCircle, 'duotone'],
  'printer-bold-duotone': [Printer, 'duotone'],
  'programming-bold-duotone': [TerminalWindow, 'duotone'],
  'pulse-2-bold-duotone': [Pulse, 'duotone'],
  'qr-code-bold-duotone': [QrCode, 'duotone'],
  'question-circle-bold-duotone': [Question, 'duotone'],
  'quote-bold-duotone': [Quotes, 'duotone'],
  'radar-2-bold-duotone': [Broadcast, 'duotone'],
  'refresh-circle-bold-duotone': [Recycle, 'duotone'],
  'satellite-bold-duotone': [Planet, 'duotone'],
  'server-2-bold-duotone': [HardDrives, 'duotone'],
  'settings-bold-duotone': [GearSix, 'duotone'],
  'shield-bold-duotone': [Shield, 'duotone'],
  'shield-check-bold-duotone': [ShieldCheck, 'duotone'],
  'shield-warning-bold-duotone': [ShieldWarning, 'duotone'],
  'smartphone-2-bold-duotone': [DeviceMobile, 'duotone'],
  'speedometer-middle-bold-duotone': [Gauge, 'duotone'],
  'sprout-bold-duotone': [Plant, 'duotone'],
  'square-academic-cap-bold-duotone': [GraduationCap, 'duotone'],
  'stars-bold-duotone': [Sparkle, 'duotone'],
  'stars-minimalistic-bold-duotone': [Sparkle, 'duotone'],
  'steering-wheel-duotone': [SteeringWheel, 'duotone'],
  'streets-navigation-bold-duotone': [NavigationArrow, 'duotone'],
  'sun-2-bold-duotone': [Sun, 'duotone'],
  'sun-bold-duotone': [SunDim, 'duotone'],
  't-shirt-bold-duotone': [TShirt, 'duotone'],
  'table-bold-duotone': [Table, 'duotone'],
  'target-bold-duotone': [Target, 'duotone'],
  'temperature-bold-duotone': [ThermometerHot, 'duotone'],
  'test-tube-bold-duotone': [TestTube, 'duotone'],
  'thermometer-bold-duotone': [Thermometer, 'duotone'],
  'trash-bin-trash-bold-duotone': [Trash, 'duotone'],
  'tree-bold-duotone': [Tree, 'duotone'],
  'truck-bold-duotone': [Truck, 'duotone'],
  'upload-square-bold-duotone': [FileArrowUp, 'duotone'],
  'user-bold-duotone': [User, 'duotone'],
  'user-check-rounded-bold-duotone': [UserCheck, 'duotone'],
  'users-group-rounded-bold-duotone': [UsersThree, 'duotone'],
  'vault-duotone': [Vault, 'duotone'],
  'verified-check-bold-duotone': [SealCheck, 'duotone'],
  'volume-cross-bold-duotone': [SpeakerSlash, 'duotone'],
  'volume-loud-bold-duotone': [SpeakerHigh, 'duotone'],
  'wallet-money-bold-duotone': [Wallet, 'duotone'],
  'water-bold-duotone': [Waves, 'duotone'],
  'water-sun-bold-duotone': [Waves, 'duotone'],
  'waterdrops-bold-duotone': [Drop, 'duotone'],
  'wi-fi-bold-duotone': [WifiHigh, 'duotone'],
  'wi-fi-off-bold-duotone': [WifiSlash, 'duotone'],
  'widget-2-bold-duotone': [SquaresFour, 'duotone'],
  'widget-bold-duotone': [SquaresFour, 'duotone'],
  'wind-bold-duotone': [Wind, 'duotone'],
};

/**
 * PremiumIcon — renders handcrafted Phosphor Precision Duotone / Hairline React icons
 * offline with zero CDN requests and zero hand-authored SVG blobs.
 */
export function PremiumIcon({
  name,
  size,
  weight,
  strokeWidth: _strokeWidth,
  absoluteStrokeWidth: _absoluteStrokeWidth,
  className = '',
  ...rest
}) {
  const entry = PHOSPHOR_REGISTRY[name];
  if (!entry) return null;
  const [IconComponent, defaultWeight] = entry;
  const dim = size != null ? size : '1em';
  return (
    <IconComponent
      size={dim}
      weight={weight || defaultWeight}
      aria-hidden={rest['aria-label'] ? undefined : true}
      className={`shrink-0 ${className}`.trim()}
      {...rest}
    />
  );
}

/**
 * Factory returning a drop-in React icon component compatible with standard
 * icon props (`size`, `weight`, `className`, `aria-hidden`, etc.).
 */
export function createPremiumIcon(iconKey, displayName, explicitWeight) {
  function BoundPremiumIcon({
    size,
    weight,
    strokeWidth: _strokeWidth,
    absoluteStrokeWidth: _absoluteStrokeWidth,
    className = '',
    ...rest
  }) {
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

// Curated Phosphor-backed component exports (backwards-compatible names across all routes)
export const SolarAddCircle = createPremiumIcon('add-circle-bold-duotone', 'SolarAddCircle', 'regular');
export const SolarMinusCircle = createPremiumIcon('minus-circle-bold-duotone', 'SolarMinusCircle', 'regular');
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
export const SolarCertificate = createPremiumIcon('certificate-duotone', 'SolarCertificate');
export const SolarChart = createPremiumIcon('chart-2-bold-duotone', 'SolarChart');
export const SolarChartSquare = createPremiumIcon('chart-square-bold-duotone', 'SolarChartSquare');
export const SolarCheckCircle = createPremiumIcon('check-circle-bold-duotone', 'SolarCheckCircle');
export const SolarChecklist = createPremiumIcon('checklist-minimalistic-bold-duotone', 'SolarChecklist');
export const SolarClipboardCheck = createPremiumIcon('clipboard-check-bold-duotone', 'SolarClipboardCheck');
export const SolarClipboardList = createPremiumIcon('clipboard-list-bold-duotone', 'SolarClipboardList');
export const SolarClock = createPremiumIcon('clock-circle-bold-duotone', 'SolarClock');
export const SolarCloseCircle = createPremiumIcon('close-circle-bold-duotone', 'SolarCloseCircle', 'regular');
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
export const SolarMoped = createPremiumIcon('moped-duotone', 'SolarMoped');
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
export const SolarSteeringWheel = createPremiumIcon('steering-wheel-duotone', 'SolarSteeringWheel');
export const SolarSun = createPremiumIcon('sun-2-bold-duotone', 'SolarSun');
export const SolarShirt = createPremiumIcon('t-shirt-bold-duotone', 'SolarShirt');
export const SolarTable = createPremiumIcon('table-bold-duotone', 'SolarTable');
export const SolarTree = createPremiumIcon('tree-bold-duotone', 'SolarTree');
export const SolarTruck = createPremiumIcon('truck-bold-duotone', 'SolarTruck');
export const SolarTuning = createPremiumIcon('tuning-2-bold-duotone', 'SolarTuning');
export const SolarUsers = createPremiumIcon('users-group-rounded-bold-duotone', 'SolarUsers');
export const SolarVault = createPremiumIcon('vault-duotone', 'SolarVault');
export const SolarVerified = createPremiumIcon('verified-check-bold-duotone', 'SolarVerified');
export const SolarWallet = createPremiumIcon('wallet-money-bold-duotone', 'SolarWallet');
export const SolarWater = createPremiumIcon('water-sun-bold-duotone', 'SolarWater');

export default PremiumIcon;
