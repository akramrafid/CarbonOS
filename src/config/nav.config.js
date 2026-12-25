// Application navigation. Plain data: icons are Solar icon names rendered by components/ui/PremiumIcon.
// An item with a `capability` shows that capability's status (inference/capabilities.json) in the menu and on its page.
import {
  WORKSPACE_SECTIONS,
  WORKSPACE_PATH,
  DEFAULT_SECTION_ID,
  getSection,
  isWorkspacePath,
  sectionHref,
} from './workspaceSections.js';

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
    capability: section.capability,
  };
};

export const navConfig = {
  groups: [
    {
      id: 'accounting',
      title: 'Accounting & governance',
      titleKey: 'nav.groups.accounting',
      items: ['overview', 'ledger', 'evidence', 'factors', 'periods', 'compliance', 'metrics'].map(sectionItem),
    },
    {
      id: 'intelligence',
      title: 'Intelligence & planning',
      titleKey: 'nav.groups.intelligence',
      items: [
        sectionItem('climate'),
        sectionItem('decarbonization'),
        sectionItem('copilot'),
        sectionItem('supply-chain'),
      ],
    },
    {
      id: 'geospatial',
      title: 'Land & monitoring',
      titleKey: 'nav.groups.geospatial',
      items: [
        {
          id: 'climate-atlas',
          label: 'Climate Atlas',
          labelKey: 'nav.climateAtlas',
          route: '/carbon-monitoring',
          icon: 'map-bold-duotone',
          capability: 'forest_biomass',
          keywords: ['atlas', 'map', 'gis', 'biomass', 'satellite', 'sentinel', 'copernicus', 'pixel'],
        },
        {
          id: 'crop-check',
          label: 'Crop leaf check',
          labelKey: 'nav.cropCheck',
          route: '/farmers-ai',
          icon: 'leaf-bold-duotone',
          capability: 'crop_diagnosis',
          keywords: ['crop', 'farmer', 'disease', 'leaf', 'rice', 'paddy', 'photo'],
        },
      ],
    },
    {
      id: 'administration',
      title: 'Administration',
      titleKey: 'nav.groups.administration',
      items: ['organization', 'team', 'audit', 'settings'].map(sectionItem),
    },
  ],

  // Public pages, searchable from the command palette.
  marketingRoutes: [
    { id: 'home', label: 'Home', route: '/', icon: 'home-2-bold-duotone', category: 'Public site' },
    { id: 'solutions', label: 'Solutions', route: '/solutions', icon: 'widget-bold-duotone', category: 'Public site' },
    { id: 'pilot', label: 'Request a pilot', route: '/pilot', icon: 'document-add-bold-duotone', category: 'Public site' },
    { id: 'pilot-proposal', label: 'Bangladesh pilot proposal', route: '/bangladesh-pilot', icon: 'document-add-bold-duotone', category: 'Public site' },
    { id: 'how-it-works', label: 'How it works', route: '/how-it-works', icon: 'book-2-bold-duotone', category: 'Methodology' },
    { id: 'technology', label: 'Technology', route: '/technology', icon: 'cpu-bolt-bold-duotone', category: 'Methodology' },
    { id: 'framework-docs', label: 'Methods and standards', route: '/company/framework-docs', icon: 'file-code-bold-duotone', category: 'Methodology' },
    { id: 'trust', label: 'Trust and data architecture', route: '/company/trust', icon: 'shield-check-bold-duotone', category: 'Methodology' },
    { id: 'api-docs', label: 'API guide', route: '/company/api-docs', icon: 'code-2-bold-duotone', category: 'Documentation' },
    { id: 'about', label: 'About', route: '/company/about', icon: 'users-group-rounded-bold-duotone', category: 'Company' },
    { id: 'privacy', label: 'How data is handled', route: '/company/privacy', icon: 'shield-check-bold-duotone', category: 'Legal' },
    { id: 'terms', label: 'Terms and service status', route: '/company/terms', icon: 'shield-check-bold-duotone', category: 'Legal' },
  ],
};

/** True when a nav item is the page the user is on. Workspace sections also compare `?section=`. */
export function isNavItemActive(item, pathname, sectionId) {
  if (!item.route) return false;
  if (item.section) return isWorkspacePath(pathname) && (sectionId || DEFAULT_SECTION_ID) === item.section;
  return pathname === item.route;
}

/**
 * @typedef {{ id: string, label: string, labelKey?: string, route: string | null, capability?: string, groupTitle?: string, groupTitleKey?: string }} NavMatch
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

/** The capability whose status a page must state, or null. */
export const routeCapability = (pathname) => findNavItemByRoute(pathname)?.capability ?? null;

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

/** Flat search index for the command palette. */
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
        capability: item.capability,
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
      keywords: [item.id, item.label.toLowerCase()],
    });
  });
  return items;
}

/** Every workspace section, for consumers that need the full list (e.g. tests, the palette). */
export const workspaceSections = WORKSPACE_SECTIONS;

export default navConfig;
