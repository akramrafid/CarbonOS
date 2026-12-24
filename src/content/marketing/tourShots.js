/**
 * The pictures of the product on the homepage: real pages of this release with the fictional company, taken by
 * scripts/capture_product_tour.mjs, as a desktop and as a phone shows them. `wait` is what has to be on the page first.
 */
export const TOUR_IMAGE_BASE = '/marketing/tour';
export const TOUR_SIZE = {
  desktop: { width: 1440, height: 860, widths: [960, 1440] },
  phone: { width: 390, height: 700, widths: [780] },
};
export const TOUR_SHOTS = {
  overview: { route: '/platform/esg', wait: '[data-cc-total=ready]' },
  ledger: { route: '/platform/esg?section=ledger', wait: 'tbody tr' },
  evidence: { route: '/platform/esg?section=evidence&view=intake', wait: '[data-demo-runtime]' },
  periods: { route: '/platform/esg?section=periods', wait: '[data-run-total]' },
  monitoring: { route: '/platform/esg?section=observatory', wait: '[data-layer-shown]' },
};
