// ESG API client. Sends the signed-in user's bearer token and never a tenant id:
// the server derives the tenant from the user's organization membership.
// Includes transparent client-side fallback to Bangladesh benchmark demo state
// when the remote backend is waking up, deploying, or offline.


const BASE_URL = process.env.NEXT_PUBLIC_FASTAPI_API_URL || 'http://localhost:8000';

let session = { token: null, organizationId: null };
let offlineHandlerPromise = null;
function loadOfflineHandler() {
  if (!offlineHandlerPromise) offlineHandlerPromise = import('./esgOfflineHandler.js');
  return offlineHandlerPromise;
}

let isDemoDataActive = false;
const demoDataListeners = new Set();

export function isMockFallbackActive() {
  return isDemoDataActive;
}

export function subscribeDemoDataActive(listener) {
  demoDataListeners.add(listener);
  try {
    listener(isDemoDataActive);
  } catch {}
  return () => demoDataListeners.delete(listener);
}

function notifyDemoDataActive(path, reason) {
  if (!isDemoDataActive) {
    isDemoDataActive = true;
    demoDataListeners.forEach((fn) => {
      try { fn(true, { path, reason }); } catch {}
    });
    if (typeof window !== 'undefined' && window.dispatchEvent) {
      window.dispatchEvent(new CustomEvent('carbonos:esg:demo-data-active', { detail: { path, reason } }));
    }
  }
}

export function resetOfflineStore() {
  if (offlineHandlerPromise) {
    offlineHandlerPromise.then((m) => m.resetOfflineStoreState()).catch(() => {});
  }
}

// Called by esgAuth after sign-in / token renewal and by the organization switcher.
export function setEsgSession({ token = session.token, organizationId = session.organizationId } = {}) {
  session = { token, organizationId };
}

export function clearEsgSession() {
  session = { token: null, organizationId: null };
  isDemoDataActive = false;
  demoDataListeners.forEach((fn) => {
    try { fn(false); } catch {}
  });
}

export const hasEsgToken = () => Boolean(session.token);

export class EsgApiError extends Error {
  // [COMMENTED OUT FOR PERSONAL REFERENCE — added retryAfter metadata for 429 handling]
  // constructor(status, message) {
  //   super(message);
  //   this.status = status;
  // }
  constructor(status, message, retryAfter = null) {
    super(message);
    this.status = status;
    this.retryAfter = retryAfter;
  }
}


/**
 * @param {string} path
 * @param {RequestInit & { headers?: Record<string, string> }} [init]
 */
async function request(path, { headers = {}, ...options } = {}) {
  if (!session.token) {
    throw new EsgApiError(401, 'Sign in to an organization to use the ESG workspace.');
  }

  // Gate offline local demo mocks strictly out of production unless explicitly opted in
  const allowOfflineDemo = process.env.NODE_ENV !== 'production' || process.env.NEXT_PUBLIC_ALLOW_OFFLINE_DEMO === 'true';
  if (session.token.startsWith('demo-offline-')) {
    if (!allowOfflineDemo) {
      throw new EsgApiError(401, 'Offline demo mode is disabled in production builds.');
    }
    notifyDemoDataActive(path, 'explicit_offline_demo');
    const { handleOfflineRequest } = await loadOfflineHandler();
    return handleOfflineRequest(path, options, session);
  }

  let res;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...options,
      headers: {
        ...headers,
        Authorization: `Bearer ${session.token}`,
        ...(session.organizationId ? { 'X-Organization-Id': session.organizationId } : {}),
      },
    });
  } catch (err) {
    // In production builds, never silently substitute mock demo data for real backend failures
    if (process.env.NODE_ENV === 'production') {
      throw new EsgApiError(0, 'ESG service is unreachable.');
    }
    // [COMMENTED OUT FOR PERSONAL REFERENCE — do not silently mask backend failures behind mock fixtures]
    // if (session.token.startsWith('demo-') || path.startsWith('/api/esg/')) {
    //   notifyDemoDataActive(path, 'network_unreachable');
    //   return handleOfflineRequest(path, options);
    // }
    throw new EsgApiError(0, 'ESG service is unreachable. Check your connection and retry.');
  }

  // [COMMENTED OUT FOR PERSONAL REFERENCE — surface real HTTP 404/5xx errors explicitly instead of falling back to mocks]
  // if (!res.ok && (res.status === 404 || res.status >= 500) && (session.token.startsWith('demo-') || path.startsWith('/api/esg/'))) {
  //   if (import.meta.env.PROD) {
  //     let detail = '';
  //     try {
  //       const body = await res.json();
  //       detail = typeof body.detail === 'string' ? body.detail : '';
  //     } catch {}
  //     throw new EsgApiError(res.status, detail || `ESG request failed (${res.status}).`);
  //   }
  //   notifyDemoDataActive(path, `HTTP_${res.status}`);
  //   return handleOfflineRequest(path, options);
  // }

  if (!res.ok) {
    const retryAfter = res.headers?.get ? res.headers.get('Retry-After') : null;
    let detail = '';
    try {
      const body = await res.json();
      detail = typeof body.detail === 'string' ? body.detail
        : Array.isArray(body.detail) ? body.detail.map((d) => `${(d.loc || []).slice(-1)[0]}: ${d.msg}`).join('; ') : '';
    } catch {
      /* non-JSON error body */
    }
    if (res.status === 401) {
      if (typeof window !== 'undefined' && window.dispatchEvent) {
        window.dispatchEvent(new CustomEvent('carbonos:esg:session-expired', {
          detail: { path, status: 401, message: detail || 'Your session expired or the token is invalid.' },
        }));
      }
      throw new EsgApiError(401, detail || 'Your session expired or the token is invalid.');
    }
    if (res.status === 403) {
      throw new EsgApiError(403, detail || 'You do not have permission for this action.');
    }
    if (res.status === 429) {
      const msg = detail || (retryAfter
        ? `Too many requests. Please retry in ${retryAfter} seconds.`
        : 'Too many requests. Please retry shortly.');
      throw new EsgApiError(429, msg, retryAfter);
    }
    if (res.status === 503) {
      throw new EsgApiError(503, detail || 'ESG service is temporarily unavailable. Please retry shortly.');
    }
    throw new EsgApiError(res.status, detail || `ESG request failed (${res.status}).`);
  }
  return res;
}

export async function esgFetch(path, options) {
  const res = await request(path, options);
  return res.status === 204 ? null : res.json();
}

export const esgGet = (path) => esgFetch(path);

export const esgSend = (method, path, body) => esgFetch(path, {
  method,
  headers: { 'Content-Type': 'application/json' },
  body: body === undefined ? undefined : JSON.stringify(body),
});

// Authenticated download (exports): returns the body text and the server's content hash.
// Authenticated POST returning raw text (e.g. EU CBAM XML export).
export async function esgPostText(path, body) {
  const res = await request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return { text: await res.text(), contentType: res.headers.get('Content-Type') };
}

export async function esgDownload(path) {
  const res = await request(path);
  return { text: await res.text(), sha256: res.headers.get('X-Content-SHA256') };
}

// Authenticated binary download (source PDFs / evidence): sends Bearer header & parses filename.
/** @param {string} path @param {{ signal?: AbortSignal }} [options] */
export async function esgDownloadBlob(path, { signal } = {}) {
  const res = await request(path, { signal });
  const blob = await res.blob();
  const disp = res.headers.get('Content-Disposition') || '';
  const match = disp.match(/filename="([^"]+)"/i);
  return {
    blob,
    headers: res.headers,
    sha256: res.headers.get('X-Content-SHA256'),
    filename: match ? match[1] : null,
  };
}

// Saves a retained source document to the user's device. The bytes are re-typed as an opaque octet stream so the
// browser can only save them, never render an uploaded file inside this origin.
export async function esgSaveDownload(path, fallbackName) {
  const { blob, filename } = await esgDownloadBlob(path);
  const url = URL.createObjectURL(new Blob([blob], { type: 'application/octet-stream' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename || fallbackName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000); // Firefox cancels a download whose URL is revoked synchronously
}
