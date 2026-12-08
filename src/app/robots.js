import { SITE_URL } from '../lib/site';

/** Same crawl policy as the previous public/robots.txt, plus /dev/ (development-only routes). */
export default function robots() {
  return {
    rules: [{ userAgent: '*', allow: '/', disallow: ['/dashboard/', '/platform/', '/api/', '/dev/'] }],
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
