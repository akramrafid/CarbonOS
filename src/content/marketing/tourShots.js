/**
 * Product-tour screenshots: real captures of CarbonOS routes in demo mode, produced by
 * scripts/capture_product_tour.mjs against the E2E stack (next dev + local ESG API in isolated_demo mode), so the ESG
 * workspace shows its labelled sample tenant instead of the offline notice (see 04_ASSET_PROVENANCE_AND_LICENSES.md).
 * `steps` are the clicks the capture script performs before taking the picture.
 */
export const TOUR_IMAGE_BASE = '/marketing/tour';
export const TOUR_IMAGE_WIDTHS = [640, 1280];
export const TOUR_IMAGE_SIZE = { width: 1280, height: 800 };

export const TOUR_SHOTS = {
  overview: { route: '/platform/saas-dashboard', steps: [] },
  ledger: { route: '/platform/esg', steps: [{ tab: /^Accounting & Factors$/ }] },
  evidence: { route: '/platform/esg', steps: [{ tab: /^Bill Intake & Analysis$/ }] },
  monitoring: { route: '/carbon-monitoring', steps: [] },
  mrv: { route: '/platform/mrv-dashboard', steps: [] },
  reporting: { route: '/platform/esg', steps: [{ tab: /^Accounting & Factors$/ }, { tab: /^Disclosures$/ }] },
};

export function tourImageSrcSet(id, theme, format) {
  return TOUR_IMAGE_WIDTHS.map((w) => `${TOUR_IMAGE_BASE}/${id}-${theme}-${w}.${format} ${w}w`).join(', ');
}
