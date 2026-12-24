/**
 * Single-Source Footer Configuration (Phase 5)
 *
 * Design Principles & Constraints:
 * - Includes ONLY links that resolve to real routes under src/app.
 * - Brand block contains the logo and a short, factual mission statement.
 * - 4 structured link columns: Platform, Resources, Company, Legal.
 * - Contact email and social links are intentionally null/empty (never invented;
 *   documented in docs/copy-needed.md for user confirmation).
 * - Newsletter form and live status indicator are disabled because no dedicated
 *   public newsletter/status backend endpoint is configured.
 */

export const footerConfig = {
  brand: {
    namePrimary: 'Carbon',
    nameAccent: 'OS',
    badge: 'BD',
    homeRoute: '/',
    tagline: 'Measure. Verify. Transform.',
    missionKey: 'footer.mission',
    wordmark: 'CARBONZERO',
    copyrightEntityKey: 'footer.copyrightEntity',
  },

  cta: {
    badgeKey: 'footer.ctaBadge',
    titleKey: 'footer.ctaTitle',
    subtextKey: 'footer.ctaSubtext',
    buttonKey: 'footer.ctaButton',
    to: '/platform/esg',
  },

  columns: [
    {
      id: 'platform',
      titleKey: 'footer.columns.platform',
      links: [
        { id: 'esgWorkspace', labelKey: 'footer.links.esgWorkspace', to: '/platform/esg' },
        { id: 'carbonMonitoring', labelKey: 'footer.links.carbonMonitoring', to: '/platform/esg?section=observatory' },
        { id: 'cropCheck', labelKey: 'footer.links.cropCheck', to: '/farmers-ai' },
        { id: 'capabilities', labelKey: 'footer.links.capabilities', to: '/company/trust#capabilities' },
      ],
    },
    {
      id: 'resources',
      titleKey: 'footer.columns.resources',
      links: [
        { id: 'solutions', labelKey: 'footer.links.solutions', to: '/solutions' },
        { id: 'howItWorks', labelKey: 'footer.links.howItWorks', to: '/how-it-works' },
        { id: 'technology', labelKey: 'footer.links.technology', to: '/technology' },
        { id: 'frameworkDocs', labelKey: 'footer.links.frameworkDocs', to: '/company/framework-docs' },
        { id: 'apiDocs', labelKey: 'footer.links.apiDocs', to: '/company/api-docs' },
        { id: 'sectorMethodologies', labelKey: 'footer.links.sectorMethodologies', to: '/sectors/rice-methane' },
      ],
    },
    {
      id: 'company',
      titleKey: 'footer.columns.company',
      links: [
        { id: 'trust', labelKey: 'footer.links.trust', to: '/company/trust' },
        { id: 'about', labelKey: 'footer.links.about', to: '/company/about' },
        { id: 'pilotProposal', labelKey: 'footer.links.pilotProposal', to: '/bangladesh-pilot' },
        { id: 'pilot', labelKey: 'footer.links.pilot', to: '/pilot' },
        { id: 'careers', labelKey: 'footer.links.careers', to: '/company/careers' },
      ],
    },
    {
      id: 'legal',
      titleKey: 'footer.columns.legal',
      links: [
        { id: 'privacy', labelKey: 'footer.links.privacy', to: '/company/privacy' },
        { id: 'terms', labelKey: 'footer.links.terms', to: '/company/terms' },
      ],
    },
  ],

  /**
   * Contact & Socials:
   * Never invent contact emails or social media URLs.
   * Populate only when confirmed by the repository owner (see docs/copy-needed.md).
   */
  contact: {
    email: null,
    socialLinks: [],
  },

  /**
   * Feature Flags:
   * Omit newsletter forms or live status badges unless backed by a real endpoint.
   */
  features: {
    hasNewsletterEndpoint: false,
    hasLiveStatusEndpoint: false,
  },
};

/**
 * Helper: Returns all unique internal route paths referenced by the footer configuration.
 */
export function getAllFooterRoutes() {
  const routes = new Set();
  if (footerConfig.brand?.homeRoute) {
    routes.add(footerConfig.brand.homeRoute);
  }
  if (footerConfig.cta?.to) {
    routes.add(footerConfig.cta.to);
  }
  for (const col of footerConfig.columns) {
    for (const link of col.links) {
      if (link.to) {
        routes.add(link.to);
      }
    }
  }
  return Array.from(routes);
}

export default footerConfig;

