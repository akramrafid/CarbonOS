/**
 * The only place product names are defined. Metadata, logos' alternative text and application headings read
 * from here so they cannot drift apart.
 *
 * Logo artwork is the owner's CarbonZero master logo (Brand Guideline v1.0, commit 2a123f1); its alternative text
 * says what the artwork reads. Product copy uses CarbonOS. No document in the repository defines a legal or
 * parent-company relationship between the CarbonZero / Carbon Zero BD names and the CarbonOS product, so none is
 * stated here (see docs/carbonos-v3/phase-03/03_BRAND_AND_PRODUCT_ARCHITECTURE.md).
 */
export const BRAND = Object.freeze({
  productName: 'CarbonOS',
  descriptor: 'The Climate Intelligence Operating System',
  promise: 'Measure. Verify. Transform.',
  logoText: 'CarbonZero',
  workspaceName: 'CarbonOS Workspace',
  homeLabel: 'CarbonOS home',
});

export const BRAND_TITLE = `${BRAND.productName} | ${BRAND.descriptor}`;
export const BRAND_TITLE_TEMPLATE = `%s | ${BRAND.productName}`;

/** The picture of a shared link. A page that sets its own openGraph has to name it again. */
export const SOCIAL_IMAGE = {
  url: '/og/carbonos-og.png',
  width: 1200,
  height: 630,
  alt: `${BRAND.productName} — ${BRAND.promise} Illustrated Earth centred on Bangladesh.`,
};
