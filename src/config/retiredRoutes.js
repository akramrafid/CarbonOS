// Design prototypes taken down in P01. Their pages showed invented projects, credits, payouts or readings.
// Each old address now shows one notice. The removed source is in Git at f88ac45.
export const RETIRED_ROUTES = Object.freeze({
  '/platform/impact': 'credit_issuance',
  '/platform/ai-detection': 'deforestation_screening',
  '/platform/marketplace': 'marketplace',
  '/platform/saas-dashboard': 'scope12_accounting',
  '/platform/verification-workflow': 'external_assurance',
  '/platform/mrv-dashboard': 'live_sensors',
  '/platform/carbon-registry': 'carbon_registry_view',
  '/platform/project-onboarding': 'registry_submission',
  '/dashboard/farmer': 'farmer_payments',
  '/dashboard/farmer/earnings': 'farmer_payments',
  '/harvestguard/dashboard': 'crop_diagnosis',
  '/harvestguard/register-batch': 'crop_diagnosis',
  '/harvestguard/risk-map': 'crop_diagnosis',
});

/** Slugs directly under a prefix, for generateStaticParams. */
export const retiredSlugs = (prefix) =>
  Object.keys(RETIRED_ROUTES).filter((path) => path.startsWith(prefix)).map((path) => path.slice(prefix.length));
