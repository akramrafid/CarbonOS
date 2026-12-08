import { SITE_URL, PUBLIC_ROUTES } from '../lib/site';

/** Public marketing routes only; the enterprise workspace and /dev routes are not listed. */
export default function sitemap() {
  return PUBLIC_ROUTES.map((route) => ({
    url: `${SITE_URL}${route === '/' ? '' : route}`,
    changeFrequency: route === '/' ? 'weekly' : 'monthly',
    priority: route === '/' ? 1 : route === '/solutions' || route === '/pilot' ? 0.8 : 0.6,
  }));
}
