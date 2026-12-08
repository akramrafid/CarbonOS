import { test, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import {
  API_CONNECTION_STATES,
  ApiClientError,
  classifyConnectionState,
  probeBackendHealth,
  requestWithPolicy,
  resolveFastApiBaseUrl,
} from '../../src/lib/apiClient.js';

const origApiUrl = process.env.NEXT_PUBLIC_FASTAPI_API_URL;
const origLiveFlag = process.env.NEXT_PUBLIC_ENABLE_LIVE_BACKEND;

afterEach(() => {
  if (origApiUrl === undefined) delete process.env.NEXT_PUBLIC_FASTAPI_API_URL;
  else process.env.NEXT_PUBLIC_FASTAPI_API_URL = origApiUrl;
  if (origLiveFlag === undefined) delete process.env.NEXT_PUBLIC_ENABLE_LIVE_BACKEND;
  else process.env.NEXT_PUBLIC_ENABLE_LIVE_BACKEND = origLiveFlag;
});

test('resolveFastApiBaseUrl returns null when unconfigured instead of silently hardcoding localhost', () => {
  delete process.env.NEXT_PUBLIC_FASTAPI_API_URL;
  delete process.env.NEXT_PUBLIC_ENABLE_LIVE_BACKEND;
  assert.equal(resolveFastApiBaseUrl(), null);

  process.env.NEXT_PUBLIC_FASTAPI_API_URL = 'https://api.example.com///';
  assert.equal(resolveFastApiBaseUrl(), 'https://api.example.com');
});

test('requestWithPolicy retries idempotent GET once on 503 and succeeds on recovery', async () => {
  let calls = 0;
  const fakeFetch = async () => {
    calls++;
    if (calls === 1) return new Response('unavailable', { status: 503 });
    return new Response(JSON.stringify({ ok: true }), { status: 200, headers: { 'X-Request-Id': 'req-42' } });
  };

  const res = await requestWithPolicy('https://api.example.com/healthz', {
    method: 'GET',
    maxRetries: 1,
    fetchImpl: fakeFetch,
  });
  assert.equal(calls, 2);
  assert.equal(res.status, 200);
});

test('requestWithPolicy never retries non-idempotent POST or 401/403 auth errors', async () => {
  let calls = 0;
  const fakeFetch = async () => {
    calls++;
    return new Response(JSON.stringify({ detail: 'Unauthorized' }), { status: 401 });
  };
  await assert.rejects(
    requestWithPolicy('https://api.example.com/api/esg/activities', {
      method: 'POST',
      maxRetries: 2,
      fetchImpl: fakeFetch,
    }),
    (err) => err instanceof ApiClientError && err.status === 401 && err.connectionState === API_CONNECTION_STATES.SESSION_EXPIRED
  );
  assert.equal(calls, 1);
});

test('requestWithPolicy aborts and classifies timeout cleanly', async () => {
  const hangingFetch = (_url, { signal }) =>
    new Promise((_resolve, reject) => {
      signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')));
    });

  await assert.rejects(
    requestWithPolicy('https://api.example.com/slow', {
      method: 'GET',
      timeoutMs: 30,
      maxRetries: 0,
      fetchImpl: hangingFetch,
    }),
    (err) => err instanceof ApiClientError && err.isTimeout === true && err.connectionState === API_CONNECTION_STATES.TIMEOUT
  );
});

test('probeBackendHealth returns offline_demo_available when baseUrl is null', async () => {
  const res = await probeBackendHealth(null);
  assert.equal(res.ok, false);
  assert.equal(res.state, API_CONNECTION_STATES.OFFLINE_DEMO_AVAILABLE);
  assert.equal(classifyConnectionState(403), API_CONNECTION_STATES.AUTH_REQUIRED);
});
