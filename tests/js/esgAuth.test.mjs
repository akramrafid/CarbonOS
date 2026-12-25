import { test, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import {
  requestDemoSession,
  loadSession,
  DEMO_SESSION_KEY,
  getStoredDemoSession,
  isDemoSignedOut,
  resumeDemo,
  signOut,
} from '../../src/lib/esgAuth.js';
import { hasEsgToken } from '../../src/lib/esgApi.js';

const originalFetch = globalThis.fetch;
const originalWindow = globalThis.window;
const originalApiUrl = process.env.NEXT_PUBLIC_FASTAPI_API_URL;

const remoteSession = {
  access_token: 'sample-token',
  tenant_id: 'sample-tenant',
  is_demo: true,
  expires_in: 7200,
  personas: {
    owner: { token: 'sample-token', role: 'org_owner' },
    reviewer: { token: 'review-token', role: 'auditor' },
  },
};

function makeStorage() {
  const map = new Map();
  return {
    get length() {
      return map.size;
    },
    key: (i) => Array.from(map.keys())[i] ?? null,
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
    removeItem: (k) => map.delete(k),
    clear: () => map.clear(),
  };
}

beforeEach(() => {
  const sessionStorage = makeStorage();
  const localStorage = makeStorage();
  globalThis.window = {
    sessionStorage,
    localStorage,
    location: { origin: 'http://localhost:3000', href: 'http://localhost:3000/platform/esg' },
  };
  process.env.NEXT_PUBLIC_FASTAPI_API_URL = 'http://127.0.0.1:8000';
});

afterEach(() => {
  globalThis.fetch = originalFetch;
  if (originalWindow === undefined) delete globalThis.window;
  else globalThis.window = originalWindow;
  if (originalApiUrl === undefined) delete process.env.NEXT_PUBLIC_FASTAPI_API_URL;
  else process.env.NEXT_PUBLIC_FASTAPI_API_URL = originalApiUrl;
});

test('concurrent requestDemoSession calls deduplicate into a single in-flight fetch', async () => {
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    await new Promise((resolve) => setTimeout(resolve, 15));
    return Response.json(remoteSession);
  };
  const [first, second] = await Promise.all([requestDemoSession(), requestDemoSession()]);
  assert.equal(calls, 1);
  assert.equal(first.tenant_id, remoteSession.tenant_id);
  assert.equal(second.access_token, remoteSession.access_token);
  assert.equal(getStoredDemoSession().access_token, remoteSession.access_token);
});

test('the demo session request is a CORS simple request (no body, no custom headers, so no preflight)', async () => {
  let init;
  globalThis.fetch = async (_url, options) => {
    init = options;
    return Response.json(remoteSession);
  };
  await requestDemoSession();
  assert.equal(init.method, 'POST');
  assert.equal(init.body, undefined);
  assert.equal(init.headers, undefined);
});

test('malformed demo session response missing token or tenant rejects fail-closed with 502', async () => {
  globalThis.fetch = async () => Response.json({ is_demo: true });
  await assert.rejects(requestDemoSession(), (e) => e.status === 502);
  assert.equal(getStoredDemoSession(), null);
  assert.equal(hasEsgToken(), false);
});

test('auth failure 401/403/503 never silently falls back to an offline demo session', async () => {
  for (const status of [401, 403, 429, 503]) {
    globalThis.fetch = async () => new Response(JSON.stringify({ detail: `Error ${status}` }), { status });
    await assert.rejects(loadSession(), (e) => e.status === status);
    assert.equal(getStoredDemoSession(), null);
    assert.equal(hasEsgToken(), false);
  }
});

test('signing out clears demo credentials and keeps demo signed out until resumeDemo is called', async () => {
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    return Response.json(remoteSession);
  };
  const active = await loadSession();
  assert.equal(active.isDemo, true);
  await signOut();
  assert.equal(getStoredDemoSession(), null);
  assert.equal(hasEsgToken(), false);
  assert.equal(isDemoSignedOut(), true);
  assert.equal(await loadSession(), null);
  assert.equal(calls, 1);
  resumeDemo();
  assert.equal(isDemoSignedOut(), false);
  assert.equal((await loadSession()).isDemo, true);
  assert.equal(calls, 2);
});

test('network failure propagates status 0 and remains recoverable on retry', async () => {
  globalThis.fetch = async () => {
    throw new TypeError('network failed');
  };
  await assert.rejects(loadSession(), (e) => e.status === 0);
  globalThis.fetch = async () => Response.json(remoteSession);
  assert.equal((await loadSession()).isDemo, true);
});

const storeExpired = () => window.sessionStorage.setItem(DEMO_SESSION_KEY, JSON.stringify({
  ...remoteSession, active_persona: 'reviewer', seed_summary: { live_bill: 'bill' }, expires_at: Math.floor(Date.now() / 1000) - 60,
}));

test('an expired demo session is renewed in the same workspace, with the same role', async () => {
  storeExpired();
  assert.equal(getStoredDemoSession(), null);
  const urls = [];
  globalThis.fetch = async (url) => { urls.push(url); return Response.json({ ...remoteSession, access_token: 'new-token', seed_summary: {} }); };
  const user = await loadSession();
  assert.deepEqual(urls.map((u) => new URL(u).pathname), ['/api/esg/demo/renew']);
  assert.equal(user.activePersona, 'reviewer');
  assert.equal(getStoredDemoSession().access_token, 'new-token');
  assert.equal(getStoredDemoSession().seed_summary.live_bill, 'bill');
});

test('when the workspace is gone a new one opens; when the service is away nothing is lost', async () => {
  storeExpired();
  globalThis.fetch = async () => { throw new TypeError('network failed'); };
  await assert.rejects(loadSession(), (e) => e.status === 0);
  assert.ok(window.sessionStorage.getItem(DEMO_SESSION_KEY));
  globalThis.fetch = async (url) => (String(url).endsWith('/renew') ? new Response('{}', { status: 404 }) : Response.json({ ...remoteSession, tenant_id: 'second' }));
  assert.equal((await loadSession()).demoSession.tenant_id, 'second');
});

test('without a configured service there is no demo session and no stand-in data', async () => {
  delete process.env.NEXT_PUBLIC_FASTAPI_API_URL;
  await assert.rejects(loadSession(), (e) => e.status === 0);
  assert.equal(getStoredDemoSession(), null);
});
