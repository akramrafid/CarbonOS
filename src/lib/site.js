/**
 * Public site configuration shared by metadata, sitemap and robots.
 *
 * shortcut: the canonical host defaults to the only deployment verified in this repository
 * (carbon-os-beta.vercel.app); set NEXT_PUBLIC_SITE_URL once the owner confirms a production domain.
 */
const DEFAULT_SITE_URL = 'https://carbon-os-beta.vercel.app';

function normaliseUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === 'https:' || url.hostname === '127.0.0.1' || url.hostname === 'localhost'
      ? url.origin
      : DEFAULT_SITE_URL;
  } catch {
    return DEFAULT_SITE_URL;
  }
}

export const SITE_URL = normaliseUrl(process.env.NEXT_PUBLIC_SITE_URL || DEFAULT_SITE_URL);

/** Indexable public marketing routes (the enterprise app and dev routes are excluded). */
export const PUBLIC_ROUTES = [
  '/',
  '/solutions',
  '/pilot',
  '/bangladesh-pilot',
  '/how-it-works',
  '/technology',
  '/company/about',
  '/company/trust',
  '/company/framework-docs',
  '/company/api-docs',
  '/company/careers',
  '/company/privacy',
  '/company/terms',
  '/sectors/solar-irrigation',
  '/sectors/rice-methane',
  '/sectors/clean-cookstoves',
  '/sectors/waste-to-energy',
  '/sectors/mangrove-carbon',
  '/sectors/brick-kilns',
];

const EMAIL_PATTERN = /^[^\s@<>()[\]\\,;:"]+@[^\s@<>()[\]\\,;:"]+\.[a-z]{2,}$/i;

/**
 * Pilot contact address, only when the owner configures NEXT_PUBLIC_PILOT_CONTACT_EMAIL.
 * No address is invented: without it the pilot page offers copy/download only.
 */
export function getPilotContactEmail(value = process.env.NEXT_PUBLIC_PILOT_CONTACT_EMAIL) {
  const email = String(value || '').trim();
  return EMAIL_PATTERN.test(email) ? email : null;
}
