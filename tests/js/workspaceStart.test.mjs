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

test('the early requests of Industrial Monitoring are exactly those of its views', async () => {
  const { lastDays, tree } = await import('../../src/views/platform/esg/monitoring/monitoringModel.js');
  const at = '2026-03-01T19:30:00Z'; // already the next day in Dhaka
  const point = (id, parent_id, nature = 'COUNTER', facility_id = 'f2') => ({ id, parent_id, nature, facility_id });
  const overview = { now: at, facilities: [{ id: 'f1', time_zone: 'UTC' }, { id: 'f2', time_zone: 'Asia/Dhaka' }], points: [point('lone', null), point('b', 'main'), point('main', null), point('state', null, 'STATE')] };
  const { start, end } = lastDays(7, at, 'Asia/Dhaka');
  const run = async (search) => {
    const asked = [];
    const page = {};
    const answer = (url) => ({ ok: true, clone: () => ({ json: async () => (url.endsWith('/overview') ? overview : url.endsWith('/session') ? { access_token: 't', tenant_id: 'o' } : { items: [] }) }) });
    const f = new Function('window', 'sessionStorage', 'fetch', 'location', `(${workspaceStart})('')`);
    f(page, { getItem: () => null }, (url) => { asked.push(url); return Promise.resolve(answer(url)); }, { search });
    await new Promise((done) => setTimeout(done, 20));
    return asked.filter((url) => url.includes('/meters/') && !url.endsWith('/overview')).map((url) => url.replace('/api/esg/meters/', '')).sort();
  };
  const days = `start=${start}&end=${end}`;
  const report = (id) => `points/${id}/report?${days}&step=hour`;
  const first = tree(overview.points)[0].id;
  assert.equal(first, 'main');
  assert.deepEqual(await run('?section=monitoring'), [`balance?facility_id=f2&${days}`, ...['b', 'lone', 'main'].map(report)]);
  assert.deepEqual(await run('?section=monitoring&view=meter'), [`points/${first}`, report(first)]);
  assert.deepEqual(await run('?section=monitoring&view=meter&meter=b'), ['points/b', report('b')]);
  assert.deepEqual(await run('?section=monitoring&view=incidents'), ['incidents?facility_id=f2&limit=100&only_open=true']);
  assert.deepEqual(await run('?section=monitoring&view=compare'), [`balance?facility_id=f2&${days}`, 'bills?facility_id=f2']);
  for (const nothing of ['?section=monitoring&view=devices', '?section=monitoring&facility=f1', '?section=monitoring&from=2026-01-01&to=2026-01-02']) assert.deepEqual(await run(nothing), []);
});

test('the early request of Carbon Projects is the one its page makes, and only for the list or one project', async () => {
  const run = async (search) => {
    const asked = [];
    const answer = (body) => ({ ok: true, json: async () => body, clone() { return this; } });
    const start = new Function('window', 'sessionStorage', 'fetch', 'location', `(${workspaceStart})('')`);
    start({}, { getItem: () => null }, async (path) => { asked.push(path); return answer(path.endsWith('/session') ? { access_token: 't', tenant_id: 'o' } : { items: [] }); }, { search });
    await new Promise((done) => { setTimeout(done, 5); });
    return asked.filter((path) => path.includes('/carbon/'));
  };
  assert.deepEqual(await run('?section=carbon-projects'), ['/api/esg/carbon/projects?limit=50']);
  assert.deepEqual(await run('?section=carbon-projects&project=a%2Fb&part=risk'), ['/api/esg/carbon/projects/a%2Fb']);
  for (const nothing of ['', '?section=ledger', '?section=carbon-projects&view=prices']) assert.deepEqual(await run(nothing), []);
  const { readFileSync } = await import('node:fs');
  assert.match(readFileSync(new URL('../../src/views/platform/esg/carbon/ProjectList.jsx', import.meta.url), 'utf8'), /PAGE = 50;/);
});
