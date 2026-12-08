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

test('requestDemoSession fetches remote demo session and persists it to sessionStorage', async () => {
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    return Response.json(remoteSession);
  };
  const first = await requestDemoSession();
  assert.equal(calls, 1);
  assert.equal(first.tenant_id, remoteSession.tenant_id);
  assert.equal(getStoredDemoSession().access_token, remoteSession.access_token);
});

test('protected deployment 403 propagates explicit error rather than silently mocking', async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({ detail: 'Demo disabled' }), { status: 403 });
  await assert.rejects(loadSession(), (e) => e.status === 403);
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

test('expired stored demo sessions are discarded cleanly', () => {
  window.sessionStorage.setItem(
    DEMO_SESSION_KEY,
    JSON.stringify({ ...remoteSession, expires_at: Math.floor(Date.now() / 1000) - 60 })
  );
  assert.equal(getStoredDemoSession(), null);
});
