/**
 * Centralized CarbonOS API Client & Connection State Machine.
 *
 * Enforces environment-aware URL resolution, bounded timeouts via AbortController,
 * caller signal cancellation, bounded non-storm retries on idempotent GETs only,
 * and explicit connection states with zero silent fallback to demo data.
 */

export const API_CONNECTION_STATES = Object.freeze({
  CONNECTING: 'connecting',
  CONNECTED: 'connected',
  AUTH_REQUIRED: 'auth_required',
  SESSION_EXPIRED: 'session_expired',
  SERVICE_UNAVAILABLE: 'service_unavailable',
  TIMEOUT: 'timeout',
  OFFLINE_DEMO_AVAILABLE: 'offline_demo_available',
  STALE_CACHED: 'stale_cached',
});

/**
 * Resolve the configured FastAPI backend URL without fabricating localhost in production.
 * Returns null when no backend URL is explicitly configured.
 * @returns {string | null}
 */
export function resolveFastApiBaseUrl() {
  const configured = (process.env.NEXT_PUBLIC_FASTAPI_API_URL || '').trim();
  if (configured) {
    return configured.replace(/\/+$/, '');
  }
  if (process.env.NEXT_PUBLIC_ENABLE_LIVE_BACKEND === 'true') {
    return 'http://localhost:8000';
  }
  if (typeof window !== 'undefined' && /** @type {any} */ (window).__CARBONOS_LIVE_BACKEND__) {
    return String(/** @type {any} */ (window).__CARBONOS_LIVE_BACKEND__).replace(/\/+$/, '');
  }
  return null;
}

/**
 * Return true only when a FastAPI backend endpoint is explicitly configured.
 */
export function hasConfiguredFastApiBackend() {
  return Boolean(resolveFastApiBaseUrl());
}

/**
 * Map HTTP status / error kind into an explicit UI connection state.
 * @param {number} status
 * @param {boolean} [isTimeout]
 */
export function classifyConnectionState(status, isTimeout = false) {
  if (isTimeout) return API_CONNECTION_STATES.TIMEOUT;
  if (status === 401) return API_CONNECTION_STATES.SESSION_EXPIRED;
  if (status === 403) return API_CONNECTION_STATES.AUTH_REQUIRED;
  if (status === 0 || status === 502 || status === 503 || status === 504) {
    return API_CONNECTION_STATES.SERVICE_UNAVAILABLE;
  }
  if (status >= 200 && status < 300) return API_CONNECTION_STATES.CONNECTED;
  return API_CONNECTION_STATES.SERVICE_UNAVAILABLE;
}

export class ApiClientError extends Error {
  /**
   * @param {string} message
   * @param {object} [meta]
   * @param {number} [meta.status]
   * @param {string} [meta.connectionState]
   * @param {string | null} [meta.requestId]
   * @param {boolean} [meta.isTimeout]
   */
  constructor(message, meta = {}) {
    super(message);
    this.name = 'ApiClientError';
    this.status = meta.status ?? 0;
    this.connectionState = meta.connectionState || classifyConnectionState(this.status, Boolean(meta.isTimeout));
    this.requestId = meta.requestId ?? null;
    this.isTimeout = Boolean(meta.isTimeout);
  }
}

/**
 * Execute a bounded HTTP request with AbortController timeout, cancellation forwarding,
 * and non-storm retry (at most 1 retry for idempotent GET on 503/504/network error).
 *
 * @param {string} url
 * @param {object} [options]
 * @param {string} [options.method]
 * @param {Record<string, string>} [options.headers]
 * @param {any} [options.body]
 * @param {number} [options.timeoutMs]
 * @param {number} [options.maxRetries]
 * @param {AbortSignal} [options.signal]
 * @param {typeof fetch} [options.fetchImpl]
 */
export async function requestWithPolicy(url, options = {}) {
  const {
    method = 'GET',
    headers = {},
    body,
    timeoutMs = 5000,
    maxRetries = method.toUpperCase() === 'GET' ? 1 : 0,
    signal: callerSignal,
    fetchImpl = globalThis.fetch,
  } = options;

  const isIdempotent = ['GET', 'HEAD', 'OPTIONS'].includes(method.toUpperCase());
  const allowedRetries = isIdempotent ? Math.min(2, Math.max(0, maxRetries)) : 0;

  let lastError = null;
  for (let attempt = 0; attempt <= allowedRetries; attempt++) {
    if (callerSignal?.aborted) {
      throw new ApiClientError('Request cancelled by caller.', {
        status: 0,
        connectionState: API_CONNECTION_STATES.SERVICE_UNAVAILABLE,
      });
    }

    const controller = typeof AbortController !== 'undefined' ? new AbortController() : null;
    let timedOut = false;
    const onCallerAbort = () => controller?.abort();
    if (callerSignal && controller) {
      callerSignal.addEventListener('abort', onCallerAbort, { once: true });
    }
    const timer =
      controller && timeoutMs > 0
        ? setTimeout(() => {
            timedOut = true;
            controller.abort();
          }, timeoutMs)
        : null;

    try {
      const response = await fetchImpl(url, {
        method,
        headers,
        body,
        signal: controller?.signal,
      });

      const requestId = response.headers?.get ? response.headers.get('X-Request-Id') : null;
      if (!response.ok) {
        if ((response.status === 503 || response.status === 504) && attempt < allowedRetries) {
          lastError = new ApiClientError(`Backend temporarily unavailable (HTTP ${response.status}).`, {
            status: response.status,
            requestId,
          });
          await new Promise((resolve) => setTimeout(resolve, 150 * (attempt + 1)));
          continue;
        }
        let detail = '';
        try {
          const parsed = await response.json();
          if (typeof parsed?.detail === 'string') detail = parsed.detail;
        } catch {
          /* ignore non-JSON body */
        }
        throw new ApiClientError(detail || `Request failed with HTTP ${response.status}.`, {
          status: response.status,
          requestId,
        });
      }

      return response;
    } catch (err) {
      if (err instanceof ApiClientError) {
        throw err;
      }
      if (callerSignal?.aborted) {
        throw new ApiClientError('Request cancelled by caller.', {
          status: 0,
          connectionState: API_CONNECTION_STATES.SERVICE_UNAVAILABLE,
        });
      }
      lastError = new ApiClientError(
        timedOut ? `Request timed out after ${timeoutMs}ms.` : 'Backend service is unreachable.',
        {
          status: 0,
          isTimeout: timedOut,
          connectionState: timedOut ? API_CONNECTION_STATES.TIMEOUT : API_CONNECTION_STATES.SERVICE_UNAVAILABLE,
        }
      );
      if (attempt < allowedRetries) {
        await new Promise((resolve) => setTimeout(resolve, 150 * (attempt + 1)));
        continue;
      }
      throw lastError;
    } finally {
      if (timer) clearTimeout(timer);
      if (callerSignal && controller) {
        callerSignal.removeEventListener('abort', onCallerAbort);
      }
    }
  }

  throw lastError || new ApiClientError('Request failed.', { status: 0 });
}

/**
 * Probe backend liveness once with a short bounded timeout.
 * Returns { ok: boolean, state: string, status: number }.
 * @param {string | null} baseUrl
 * @param {number} [timeoutMs]
 */
export async function probeBackendHealth(baseUrl, timeoutMs = 1500) {
  if (!baseUrl) {
    return { ok: false, state: API_CONNECTION_STATES.OFFLINE_DEMO_AVAILABLE, status: 0 };
  }
  try {
    const res = await requestWithPolicy(`${baseUrl}/healthz`, {
      method: 'GET',
      timeoutMs,
      maxRetries: 0,
    });
    return { ok: res.ok, state: API_CONNECTION_STATES.CONNECTED, status: res.status };
  } catch (err) {
    const status = err instanceof ApiClientError ? err.status : 0;
    const state = err instanceof ApiClientError ? err.connectionState : API_CONNECTION_STATES.SERVICE_UNAVAILABLE;
    return { ok: false, state, status };
  }
}
