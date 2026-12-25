import test from 'node:test';
import assert from 'node:assert/strict';
import { workspaceStart } from '../../src/lib/workspaceStart.js';

// The page asks for the session before the application code is there; the application must use that answer, once.
test('the early session and reference data are used once, and nothing is asked twice', async () => {
  const stored = new Map();
  const storage = { getItem: (k) => stored.get(k) ?? null, setItem: (k, v) => stored.set(k, String(v)), removeItem: (k) => stored.delete(k) };
  const asked = [];
  const session = { access_token: 'base', tenant_id: 'org', expires_in: 3600, personas: { owner: { token: 'owner-token', role: 'org_owner', sub: 'demo-x-owner' } } };
  Object.assign(globalThis, { window: globalThis, sessionStorage: storage, localStorage: storage, location: { search: '' } });
  process.env.NEXT_PUBLIC_FASTAPI_API_URL = 'http://api.test';
  globalThis.fetch = async (url, init = {}) => {
    asked.push(`${init.method || 'GET'} ${url.replace('http://api.test', '')} ${init.headers?.Authorization || ''}`.trim());
    return new Response(JSON.stringify(url.endsWith('/session') ? session : { items: [{ id: 'p1' }] }), { status: 200 });
  };
  workspaceStart('http://api.test');
  const { loadSession } = await import('../../src/lib/esgAuth.js');
  const { esgGet } = await import('../../src/lib/esgApi.js');
  assert.equal((await loadSession()).demoSession.tenant_id, 'org');
  await Promise.all(['/api/esg/me', '/api/esg/organizations', '/api/esg/activity-types', '/api/esg/periods?limit=200', '/api/esg/facilities?limit=200'].map(esgGet));
  await esgGet('/api/esg/periods/p1/calculations/latest');
  assert.equal(asked.length, 7, asked.join('\n')); // one session and six answers, all of them early
  assert.ok(asked.slice(1).every((line) => line.endsWith('Bearer owner-token')));
  await esgGet('/api/esg/periods?limit=200'); // later reads are fresh
  assert.equal(asked.length, 8);
});

test('it stays idle after signing out, and the text of the function stands alone', () => {
  assert.doesNotThrow(() => new Function(`return (${workspaceStart})`));
  let calls = 0;
  const run = new Function('window', 'sessionStorage', 'fetch', `(${workspaceStart})('http://api.test')`);
  run({}, { getItem: (k) => (k.endsWith('signed_out') ? 'true' : null) }, () => { calls += 1; });
  assert.equal(calls, 0);
});
