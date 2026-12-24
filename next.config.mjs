/** @type {import('next').NextConfig} */
const FASTAPI_BACKEND_URL = process.env.FASTAPI_BACKEND_URL || 'http://127.0.0.1:8000';
const DJANGO_BACKEND_URL = process.env.DJANGO_BACKEND_URL || 'http://127.0.0.1:8001';

const nextConfig = {
  reactStrictMode: true,
  distDir: process.env.NEXT_DIST_DIR || '.next', // tests/e2e/serve.sh keeps its build apart
  images: {
    unoptimized: true,
  },
  turbopack: {},
  // The legacy Phase 00 page now lives in docs/design-history/; it made unsourced public claims (Phase 03 Task R).
  // Temporary, so restoring it is not blocked by cached permanent redirects.
  async redirects() {
    return [
      { source: '/editorial.html', destination: '/', permanent: false },
      // Second addresses of the same page (query strings are kept).
      { source: '/carbon-monitoring', destination: '/platform/esg?section=observatory', permanent: false }, // the first Climate Atlas, replaced in P08
      { source: '/esg', destination: '/platform/esg', permanent: false },
      { source: '/carbon-registry', destination: '/platform/carbon-registry', permanent: false },
      { source: '/platform/saas', destination: '/platform/saas-dashboard', permanent: false },
      { source: '/demo-showcase', destination: '/platform/saas-dashboard', permanent: false },
      { source: '/unauthorized', destination: '/forbidden', permanent: false },
      { source: '/farmers-ai/camera', destination: '/farmers-ai', permanent: false },
      { source: '/farmers-ai/result', destination: '/farmers-ai', permanent: false },
      { source: '/harvestguard/risk-analysis/:batchId', destination: '/harvestguard/risk-map', permanent: false },
    ];
  },
  async rewrites() {
    return [
      { source: '/api/esg/:path*', destination: `${FASTAPI_BACKEND_URL}/api/esg/:path*` },
      { source: '/api/carbon/:path*', destination: `${FASTAPI_BACKEND_URL}/api/carbon/:path*` },
      { source: '/predict', destination: `${FASTAPI_BACKEND_URL}/predict` },
      { source: '/predict/:path*', destination: `${FASTAPI_BACKEND_URL}/predict/:path*` },
      { source: '/health', destination: `${FASTAPI_BACKEND_URL}/health` },
      { source: '/api/farmers-ai/:path*', destination: `${DJANGO_BACKEND_URL}/api/farmers-ai/:path*` },
      { source: '/api/diagnose', destination: `${DJANGO_BACKEND_URL}/api/diagnose` },
      { source: '/api/diagnose/:path*', destination: `${DJANGO_BACKEND_URL}/api/diagnose/:path*` },
    ];
  },
  async headers() {
    return [
      {
        source: '/(.*)',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'X-Frame-Options', value: 'DENY' },
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          { key: 'Permissions-Policy', value: 'camera=(self), microphone=(self), geolocation=(self)' },
        ],
      },
      // The name contains the hash of the content.
      { source: '/fonts/noto-sans-bengali-:hash.woff2', headers: [{ key: 'Cache-Control', value: 'public, max-age=31536000, immutable' }] },
    ];
  },
};

export default nextConfig;
