// The legacy editorial page is kept as a design-history asset, not served: it made unsourced public claims.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import nextConfig from '../../next.config.mjs';

test('/editorial.html redirects home and the page is kept out of public/', async () => {
  assert.equal(fs.existsSync('public/editorial.html'), false, 'public/editorial.html would be served again');
  assert.ok(fs.existsSync('docs/design-history/editorial.html'), 'the owner-authored page is preserved as design history');
  const redirects = await nextConfig.redirects();
  assert.deepEqual(redirects.find((r) => r.source === '/editorial.html'), { source: '/editorial.html', destination: '/', permanent: false });
  assert.doesNotMatch(fs.readFileSync('vercel.json', 'utf8'), /editorial/, 'no header exception remains for the removed page');
});
