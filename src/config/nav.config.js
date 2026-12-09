// Icons are Solar icon names (rendered by components/ui/PremiumIcon), so this config stays plain data.

export const navConfig = {
  groups: [
    {
      id: 'mrv-core',
      title: 'National MRV & Satellite',
      titleKey: 'nav.nationalMrv',
      items: [
        {
          id: 'mrv-dashboard',
          label: 'MRV Telemetry',
          labelKey: 'nav.mrvTelemetry',
          route: '/platform/mrv-dashboard',
          icon: 'pulse-2-bold-duotone',
          keywords: ['mrv', 'telemetry', 'satellite', 'emissions', 'biomass', 'sensor']
        },
        {
          id: 'carbon-monitoring',
          label: 'GIS Biomass Heatmap',
          labelKey: 'nav.biomassHeatmap',
          route: '/carbon-monitoring',
          icon: 'layers-bold-duotone',
          badge: 'Live',
          keywords: ['gis', 'map', 'biomass', 'heatmap', 'sundarbans', 'sentinel', 'landsat']
        },
        {
          id: 'carbon-registry',
          label: 'Carbon Ledger',
          labelKey: 'nav.carbonLedger',
          route: '/platform/carbon-registry',
          icon: 'database-bold-duotone',
          badge: 'Core',
          keywords: ['registry', 'ledger', 'blockchain', 'credits', 'issuance', 'retirement']
        },
        {
          id: 'verification-workflow',
          label: 'Audit & Verification',
          labelKey: 'nav.verification',
          route: '/platform/verification-workflow',
          icon: 'file-check-bold-duotone',
          keywords: ['audit', 'verification', 'vvb', 'verra', 'gold standard', 'compliance']
        },
        {
          id: 'ai-detection',
          label: 'AI Change Detection',
          labelKey: 'nav.aiDetection',
          route: '/platform/ai-detection',
          icon: 'cpu-bolt-bold-duotone',
          keywords: ['ai', 'detection', 'deforestation', 'canopy', 'computer vision']
        },
        {
          id: 'project-onboarding',
          label: 'Project Onboarding',
          labelKey: 'nav.onboarding',
          route: '/platform/project-onboarding',
          icon: 'add-folder-bold-duotone',
          keywords: ['onboarding', 'new project', 'register project', 'baseline']
        }
      ]
    },
    {
      id: 'enterprise-esg',
      title: 'Enterprise & ESG',
      titleKey: 'nav.enterpriseEsg',
      items: [
        {
          id: 'saas-dashboard',
          label: 'SaaS Accounting',
          labelKey: 'nav.saasAccounting',
          route: '/platform/saas-dashboard',
          icon: 'chart-2-bold-duotone',
          badge: 'Core',
          keywords: ['saas', 'accounting', 'scope 1', 'scope 2', 'scope 3', 'ghg']
        },
        {
          id: 'esg-workspace',
          label: 'ESG Bill Intake',
          labelKey: 'nav.esgIntake',
          route: '/platform/esg',
          icon: 'bill-list-bold-duotone',
          badge: 'Core',
          keywords: ['esg', 'utility', 'bills', 'titas', 'reb', 'desco', 'extraction', 'rag']
        },
        {
          id: 'impact-metrics',
          label: 'SDG Impact',
          labelKey: 'nav.sdgImpact',
          route: '/platform/impact',
          icon: 'graph-new-up-bold-duotone',
          keywords: ['impact', 'sdg', 'payouts', 'farmers', 'community', 'benefits']
        },
        {
          id: 'marketplace',
          label: 'Offtake Marketplace',
          labelKey: 'nav.offtakeMarketplace',
          route: '/platform/marketplace',
          icon: 'cart-large-2-bold-duotone',
          keywords: ['marketplace', 'buy', 'sell', 'offtake', 'forward contracts', 'trade']
        }
      ]
    },
    {
      id: 'agriculture',
      title: "Farmer's AI & Field",
      titleKey: 'nav.farmersAiTitle',
      items: [
        {
          id: 'farmers-ai-landing',
          label: 'Crop Health AI',
          labelKey: 'nav.cropHealth',
          route: '/farmers-ai',
          icon: 'leaf-bold-duotone',
          keywords: ['crop', 'farmer', 'disease', 'diagnosis', 'rice', 'paddy']
        },
        {
          id: 'field-camera',
          label: 'Field Camera',
          labelKey: 'nav.fieldCamera',
          route: '/farmers-ai/camera',
          icon: 'camera-bold-duotone',
          keywords: ['camera', 'photo', 'scanner', 'leaf', 'blight', 'lesion']
        },
        {
          id: 'harvestguard-dashboard',
          label: 'HarvestGuard Coop',
          labelKey: 'nav.harvestguard',
          route: '/harvestguard/dashboard',
          icon: 'shield-warning-bold-duotone',
          keywords: ['harvestguard', 'insurance', 'parametric', 'weather', 'risk', 'coop']
        },
        {
          id: 'register-batch',
          label: 'Batch Registration',
          labelKey: 'nav.batchRegistration',
          route: '/harvestguard/register-batch',
          icon: 'clipboard-list-bold-duotone',
          keywords: ['batch', 'enroll', 'farmers', 'hectares', 'nid', 'mfs']
        },
        {
          id: 'risk-map',
          label: 'Risk Map',
          labelKey: 'nav.riskMap',
          route: '/harvestguard/risk-map',
          icon: 'map-point-bold-duotone',
          keywords: ['risk map', 'flood', 'cyclone', 'drought', 'weather forecast']
        },
        {
          id: 'farmer-earnings',
          label: 'MFS Payouts',
          labelKey: 'nav.mfsPayouts',
          route: '/dashboard/farmer/earnings',
          icon: 'card-2-bold-duotone',
          keywords: ['payouts', 'bkash', 'nagad', 'earnings', 'disbursement', 'mfs']
        }
      ]
    }
  ],

  // Marketing and system links searchable via Command Palette
  marketingRoutes: [
    { id: 'home', label: 'Home Landing', route: '/', icon: 'home-2-bold-duotone', category: 'Marketing' },
    { id: 'how-it-works', label: 'How It Works', route: '/how-it-works', icon: 'book-2-bold-duotone', category: 'Education' },
    { id: 'technology', label: 'Technology Architecture', route: '/technology', icon: 'cpu-bolt-bold-duotone', category: 'Architecture' },
    { id: 'about', label: 'About Carbon Zero BD', route: '/company/about', icon: 'users-group-rounded-bold-duotone', category: 'Company' },
    { id: 'framework-docs', label: 'Article 6 Framework Docs', route: '/company/framework-docs', icon: 'file-code-bold-duotone', category: 'Documentation' },
    { id: 'api-docs', label: 'Developer API Reference', route: '/company/api-docs', icon: 'code-2-bold-duotone', category: 'Documentation' },
    { id: 'trust', label: 'Trust & Data Architecture', route: '/company/trust', icon: 'shield-check-bold-duotone', category: 'Documentation' },
    { id: 'privacy', label: 'Privacy Policy', route: '/company/privacy', icon: 'shield-check-bold-duotone', category: 'Legal' },
    { id: 'terms', label: 'Terms of Service', route: '/company/terms', icon: 'shield-check-bold-duotone', category: 'Legal' }
  ]
};

/**
 * Find nav item by current pathname
 */
export function findNavItemByRoute(pathname) {
  for (const group of navConfig.groups) {
    for (const item of group.items) {
      if (item.route === pathname) return { ...item, groupTitle: group.title };
      if (item.children) {
        for (const child of item.children) {
          if (child.route === pathname) return { ...child, parentLabel: item.label, groupTitle: group.title };
        }
      }
    }
  }
  for (const mItem of navConfig.marketingRoutes) {
    if (mItem.route === pathname) return { ...mItem, groupTitle: mItem.category };
  }
  return null;
}

/**
 * Auto-generate breadcrumb hierarchy from route pathname
 */
export function getBreadcrumbs(pathname) {
  if (pathname === '/') return [{ label: 'Home', route: '/' }];
  
  const crumbs = [{ label: 'Dashboard', route: '/platform/saas-dashboard' }];
  const match = findNavItemByRoute(pathname);

  if (match) {
    if (match.groupTitle && match.groupTitle !== 'Dashboard') {
      // Non-routable group headers must not link directly to the child page URL
      crumbs.push({ label: match.groupTitle, route: null });
    }
    if (match.parentLabel) {
      crumbs.push({ label: match.parentLabel, route: null });
    }
    crumbs.push({ label: match.label, route: match.route, isCurrent: true });
  } else {
    // Fallback: humanize path segments, linking only resolved routes
    const segments = pathname.split('/').filter(Boolean);
    let accumulated = '';
    segments.forEach((seg, idx) => {
      accumulated += `/${seg}`;
      const isLast = idx === segments.length - 1;
      const formatted = seg.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
      const resolved = isLast || findNavItemByRoute(accumulated) ? accumulated : null;
      crumbs.push({ label: formatted, route: resolved, isCurrent: isLast });
    });
  }

  return crumbs;
}

/**
 * Returns a flattened search index of all platform routes for the Command Palette
 */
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
        icon: item.icon,
        badge: item.badge,
        keywords: item.keywords || []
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
      keywords: [item.id, item.label.toLowerCase()]
    });
  });

  return items;
}

export default navConfig;
