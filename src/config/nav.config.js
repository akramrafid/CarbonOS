// Application navigation. Plain data: icons are Solar icon names rendered by components/ui/PremiumIcon.
// Every item states its availability so the shell never presents a demonstration as a working product.
import {
  WORKSPACE_SECTIONS,
  WORKSPACE_PATH,
  DEFAULT_SECTION_ID,
  getSection,
  isWorkspacePath,
  sectionHref,
} from './workspaceSections.js';

/**
 * available    — implemented against the real API (no chip)
 * needs-setup  — works only when an external service is configured (e.g. Copernicus credentials)
 * experimental — scientific or ML capability that is not validated for production use
 * sandbox      — isolated environment; no real transactions or external registry connection
 * demo         — illustrative data only
 * planned      — not built; listed so users can see it exists on the roadmap (not a link)
 */
export const NAV_STATUS = Object.freeze({
  'needs-setup': {
    label: 'Needs setup', labelKey: 'nav.status.needsSetup', noticeKey: 'nav.statusNotice.needsSetup',
    notice: 'Needs setup: this module depends on external services that must be configured for this deployment. Until they are, what it shows is sample or estimated and is labelled as such.',
  },
  experimental: {
    label: 'Experimental', labelKey: 'nav.status.experimental', noticeKey: 'nav.statusNotice.experimental',
    notice: 'Experimental: a scientific or machine-learning capability that is not validated for production use. Its outputs are not measurements.',
  },
  sandbox: {
    label: 'Sandbox', labelKey: 'nav.status.sandbox', noticeKey: 'nav.statusNotice.sandbox',
    notice: 'Sandbox: an isolated environment. No real transaction takes place and nothing is connected to an external registry.',
  },
  demo: {
    label: 'Demo', labelKey: 'nav.status.demo', noticeKey: 'nav.statusNotice.demo',
    notice: 'Demo: illustrative data only. Nothing on this page describes a real customer, project or measurement.',
  },
  planned: { label: 'Planned', labelKey: 'nav.status.planned' },
});

const sectionItem = (id) => {
  const section = getSection(id);
  return {
    id: `workspace-${id}`,
    section: id,
    label: section.label,
    labelKey: section.labelKey,
    route: sectionHref(id),
    icon: section.icon,
    requires: section.requires,
    keywords: section.keywords,
    status: 'available',
  };
};

export const navConfig = {
  apps: [
    { id: 'climate', label: 'CarbonOS', labelKey: 'nav.apps.climate', description: 'Carbon accounting and climate intelligence' },
    { id: 'field', label: 'Field & Agriculture', labelKey: 'nav.apps.field', description: 'Farmer tools, HarvestGuard and payouts' },
  ],
  groups: [
    {
      id: 'accounting',
      app: 'climate',
      title: 'Accounting & governance',
      titleKey: 'nav.groups.accounting',
      items: ['overview', 'ledger', 'evidence', 'factors', 'periods', 'compliance', 'metrics'].map(sectionItem),
    },
    {
      id: 'intelligence',
      app: 'climate',
      title: 'Intelligence & planning',
      titleKey: 'nav.groups.intelligence',
      items: [
        sectionItem('copilot'),
        {
          id: 'decarbonization-studio',
          label: 'Decarbonization Studio',
          labelKey: 'nav.decarbonizationStudio',
          route: null,
          icon: 'graph-new-up-bold-duotone',
          status: 'planned',
          keywords: ['decarbonization', 'reduction', 'scenario', 'abatement', 'targets'],
        },
        sectionItem('supply-chain'),
      ],
    },
    {
      id: 'geospatial',
      app: 'climate',
      title: 'Geospatial & monitoring',
      titleKey: 'nav.groups.geospatial',
      items: [
        {
          id: 'climate-atlas',
          label: 'Climate Atlas',
          labelKey: 'nav.climateAtlas',
          route: '/carbon-monitoring',
          icon: 'map-bold-duotone',
          status: 'needs-setup',
          keywords: ['atlas', 'map', 'gis', 'biomass', 'satellite', 'sentinel', 'copernicus', 'pixel'],
        },
        {
          id: 'digital-mrv',
          label: 'Digital MRV',
          labelKey: 'nav.digitalMrv',
          route: '/platform/mrv-dashboard',
          icon: 'pulse-2-bold-duotone',
          status: 'experimental',
          keywords: ['mrv', 'telemetry', 'monitoring', 'verification', 'sensor', 'dmrv'],
        },
        {
          id: 'carbon-registry',
          label: 'Carbon Registry',
          labelKey: 'nav.carbonRegistry',
          route: '/platform/carbon-registry',
          icon: 'verified-check-bold-duotone',
          status: 'sandbox',
          keywords: ['registry', 'credits', 'projects', 'issuance', 'retirement', 'serial'],
        },
      ],
    },
    {
      id: 'administration',
      app: 'climate',
      title: 'Administration',
      titleKey: 'nav.groups.administration',
      items: ['organization', 'team', 'audit', 'settings'].map(sectionItem),
    },
    {
      id: 'demonstrations',
      app: 'climate',
      title: 'Demonstrations',
      titleKey: 'nav.groups.demonstrations',
      collapsedByDefault: true,
      items: [
        { id: 'saas-dashboard', label: 'Demo dashboard', labelKey: 'nav.demoDashboard', route: '/platform/saas-dashboard', icon: 'chart-2-bold-duotone', status: 'demo', keywords: ['demo', 'saas', 'sample', 'showcase'] },
        { id: 'marketplace', label: 'Offtake marketplace', labelKey: 'nav.offtakeMarketplace', route: '/platform/marketplace', icon: 'cart-large-2-bold-duotone', status: 'sandbox', keywords: ['marketplace', 'offtake', 'buy', 'credits'] },
        { id: 'verification-workflow', label: 'Verification workflow', labelKey: 'nav.verification', route: '/platform/verification-workflow', icon: 'file-check-bold-duotone', status: 'demo', keywords: ['verification', 'vvb', 'audit workflow'] },
        { id: 'ai-detection', label: 'AI change detection', labelKey: 'nav.aiDetection', route: '/platform/ai-detection', icon: 'cpu-bolt-bold-duotone', status: 'demo', keywords: ['ai', 'detection', 'deforestation', 'canopy'] },
        { id: 'project-onboarding', label: 'Project onboarding', labelKey: 'nav.onboarding', route: '/platform/project-onboarding', icon: 'add-folder-bold-duotone', status: 'demo', keywords: ['onboarding', 'project', 'baseline'] },
        { id: 'impact-metrics', label: 'SDG impact', labelKey: 'nav.sdgImpact', route: '/platform/impact', icon: 'graph-new-up-bold-duotone', status: 'demo', keywords: ['impact', 'sdg', 'community'] },
      ],
    },
    {
      id: 'field',
      app: 'field',
      title: 'Field & agriculture',
      titleKey: 'nav.groups.field',
      items: [
        { id: 'farmers-ai-landing', label: 'Crop Health AI', labelKey: 'nav.cropHealth', route: '/farmers-ai', icon: 'leaf-bold-duotone', status: 'experimental', keywords: ['crop', 'farmer', 'disease', 'diagnosis', 'rice', 'paddy'] },
        { id: 'field-camera', label: 'Field Camera', labelKey: 'nav.fieldCamera', route: '/farmers-ai/camera', icon: 'camera-bold-duotone', status: 'experimental', keywords: ['camera', 'photo', 'leaf', 'blight'] },
        { id: 'harvestguard-dashboard', label: 'HarvestGuard', labelKey: 'nav.harvestguard', route: '/harvestguard/dashboard', icon: 'shield-warning-bold-duotone', status: 'demo', keywords: ['harvestguard', 'insurance', 'weather', 'risk', 'coop'] },
        { id: 'register-batch', label: 'Batch Registration', labelKey: 'nav.batchRegistration', route: '/harvestguard/register-batch', icon: 'clipboard-list-bold-duotone', status: 'experimental', keywords: ['batch', 'enroll', 'farmers', 'hectares'] },
        { id: 'risk-map', label: 'Risk Map', labelKey: 'nav.riskMap', route: '/harvestguard/risk-map', icon: 'map-point-bold-duotone', status: 'demo', keywords: ['risk map', 'flood', 'cyclone', 'drought'] },
        { id: 'farmer-earnings', label: 'MFS Payouts', labelKey: 'nav.mfsPayouts', route: '/dashboard/farmer/earnings', icon: 'card-2-bold-duotone', status: 'demo', keywords: ['payouts', 'bkash', 'nagad', 'earnings'] },
      ],
    },
  ],

  // Public pages, searchable from the command palette.
  marketingRoutes: [
    { id: 'home', label: 'Home', route: '/', icon: 'home-2-bold-duotone', category: 'Public site' },
    { id: 'solutions', label: 'Solutions', route: '/solutions', icon: 'widget-bold-duotone', category: 'Public site' },
    { id: 'pilot', label: 'Request a pilot', route: '/pilot', icon: 'document-add-bold-duotone', category: 'Public site' },
    { id: 'how-it-works', label: 'How it works', route: '/how-it-works', icon: 'book-2-bold-duotone', category: 'Methodology' },
    { id: 'technology', label: 'Technology architecture', route: '/technology', icon: 'cpu-bolt-bold-duotone', category: 'Methodology' },
    { id: 'framework-docs', label: 'Methodology and framework references', route: '/company/framework-docs', icon: 'file-code-bold-duotone', category: 'Methodology' },
    { id: 'trust', label: 'Trust and data architecture', route: '/company/trust', icon: 'shield-check-bold-duotone', category: 'Methodology' },
    { id: 'api-docs', label: 'Developer API reference', route: '/company/api-docs', icon: 'code-2-bold-duotone', category: 'Documentation' },
    { id: 'about', label: 'About', route: '/company/about', icon: 'users-group-rounded-bold-duotone', category: 'Company' },
    { id: 'privacy', label: 'Privacy policy', route: '/company/privacy', icon: 'shield-check-bold-duotone', category: 'Legal' },
    { id: 'terms', label: 'Terms of service', route: '/company/terms', icon: 'shield-check-bold-duotone', category: 'Legal' },
  ],
};

const FIELD_PREFIXES = ['/farmers-ai', '/harvestguard', '/dashboard/farmer'];

/** Which application a route belongs to (drives the sidebar's app switcher). */
export function getAppForPath(pathname = '/') {
  return FIELD_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)) ? 'field' : 'climate';
}

/** True when a nav item is the page the user is on. Workspace sections also compare `?section=`. */
export function isNavItemActive(item, pathname, sectionId) {
  if (!item.route) return false;
  if (item.section) return isWorkspacePath(pathname) && (sectionId || DEFAULT_SECTION_ID) === item.section;
  return pathname === item.route;
}

/**
 * @typedef {{ id: string, label: string, labelKey?: string, route: string | null, status?: string, groupTitle?: string, groupTitleKey?: string }} NavMatch
 * @typedef {{ label: string, labelKey?: string, route: string | null, isCurrent?: boolean }} Crumb
 */

/**
 * Find the nav item for a route (and, on the workspace route, for its section).
 * @param {string} pathname
 * @param {string | null} [sectionId]
 * @returns {NavMatch | null}
 */
export function findNavItemByRoute(pathname, sectionId) {
  for (const group of navConfig.groups) {
    for (const item of group.items) {
      if (isNavItemActive(item, pathname, sectionId)) return { ...item, groupTitle: group.title, groupTitleKey: group.titleKey };
    }
  }
  for (const mItem of navConfig.marketingRoutes) {
    if (mItem.route === pathname) return { ...mItem, groupTitle: mItem.category };
  }
  return null;
}

// Routes outside the nav that render a nav item's view (or a child page of one) take that item's status.
// A key ending in "/" matches every path under it.
const STATUS_ALIASES = Object.freeze([
  ['/carbon-registry', '/platform/carbon-registry'],
  ['/demo-showcase', '/platform/saas-dashboard'],
  ['/platform/saas', '/platform/saas-dashboard'],
  ['/dashboard/farmer', '/dashboard/farmer/earnings'],
  ['/farmers-ai/result', '/farmers-ai'],
  ['/harvestguard/risk-analysis/', '/harvestguard/risk-map'],
]);

/**
 * The nav status that applies to a page (sandbox, demo, ...), or null.
 * @param {string} pathname
 * @returns {string | null}
 */
export function routeStatus(pathname) {
  const alias = STATUS_ALIASES.find(([from]) => pathname === from || (from.endsWith('/') && pathname.startsWith(from)));
  return findNavItemByRoute(alias ? alias[1] : pathname)?.status ?? null;
}

/**
 * Breadcrumbs for the top bar: Workspace › group › page. Group headings are not links.
 * @param {string} pathname
 * @param {string | null} [sectionId]
 * @returns {Crumb[]}
 */
export function getBreadcrumbs(pathname, sectionId) {
  if (pathname === '/') return [{ label: 'Home', route: '/' }];

  /** @type {Crumb[]} */
  const crumbs = [{ label: 'Workspace', labelKey: 'nav.workspace', route: WORKSPACE_PATH }];
  const match = findNavItemByRoute(pathname, sectionId);

  if (match) {
    if (match.groupTitle) crumbs.push({ label: match.groupTitle, labelKey: match.groupTitleKey, route: null });
    crumbs.push({ label: match.label, labelKey: match.labelKey, route: match.route, isCurrent: true });
    return crumbs;
  }

  const segments = pathname.split('/').filter(Boolean);
  let accumulated = '';
  segments.forEach((seg, idx) => {
    accumulated += `/${seg}`;
    const isLast = idx === segments.length - 1;
    const formatted = seg.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
    const resolved = isLast || findNavItemByRoute(accumulated) ? accumulated : null;
    crumbs.push({ label: formatted, route: resolved, isCurrent: isLast });
  });
  return crumbs;
}

/** Flat search index for the command palette. Planned items are listed but not navigable. */
export function getAllSearchableItems() {
  const items = [];
  navConfig.groups.forEach((group) => {
    group.items.forEach((item) => {
      items.push({
        id: item.id,
        label: item.label,
        labelKey: item.labelKey,
        route: item.route,
        category: group.title,
        categoryKey: group.titleKey,
        icon: item.icon,
        status: item.status,
        requires: item.requires,
        keywords: item.keywords || [],
      });
    });
  });
  navConfig.marketingRoutes.forEach((item) => {
    items.push({
      id: item.id,
      label: item.label,
      route: item.route,
      category: item.category,
      icon: item.icon,
      status: 'available',
      keywords: [item.id, item.label.toLowerCase()],
    });
  });
  return items;
}

/** Every workspace section, for consumers that need the full list (e.g. tests, the palette). */
export const workspaceSections = WORKSPACE_SECTIONS;

export default navConfig;
