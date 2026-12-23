// ESG API client. Sends the signed-in user's bearer token and never a tenant id:
// the server derives the tenant from the user's organization membership.
// There is no fallback of any kind: when the service cannot be reached the caller gets an error and shows no figures.
// An offline demonstration runs the same Python service on this device (scripts/demo/offline.sh).

const BASE_URL = process.env.NEXT_PUBLIC_FASTAPI_API_URL || 'http://localhost:8000';

let session = { token: null, organizationId: null };

// Called by esgAuth after sign-in / token renewal and by the organization switcher.
export function setEsgSession({ token = session.token, organizationId = session.organizationId } = {}) {
  session = { token, organizationId };
}

export function clearEsgSession() {
  session = { token: null, organizationId: null };
}

export const hasEsgToken = () => Boolean(session.token);

// `fromService`: the message is the service's own explanation. Otherwise the interface words the status itself.
export class EsgApiError extends Error {
  constructor(status, message, retryAfter = null, fromService = false, code = null) {
    super(message);
    this.status = status;
    this.retryAfter = retryAfter;
    this.fromService = fromService;
    this.code = code; // the service's stable name for this refusal; the interface words it (workspace.errors)
  }
}

/**
 * What src/lib/workspaceStart.js asked for before this code had arrived.
 * @type {{ session?: Promise<Response>, ready?: Promise<void>, answers?: Record<string, Promise<Response>> }}
 */
export const started = typeof window === 'undefined' ? {} : (/** @type {any} */ (window).__workspaceStart ??= {});

/** Each early answer is used once. */
function earlyAnswer(path) {
  const key = `${session.token}${session.organizationId}${path}`;
  const answer = started.answers?.[key];
  if (answer) delete started.answers[key];
  return answer?.catch(() => null);
}

/**
 * @param {string} path
 * @param {RequestInit & { headers?: Record<string, string> }} [init]
 */
async function request(path, { headers = {}, ...options } = {}) {
  if (!session.token) {
    throw new EsgApiError(401, 'Sign in to an organization to use the ESG workspace.');
  }

  let res;
  try {
    res = (!options.method && await earlyAnswer(path)) || await fetch(`${BASE_URL}${path}`, {
      ...options,
      headers: {
        ...headers,
        Authorization: `Bearer ${session.token}`,
        ...(session.organizationId ? { 'X-Organization-Id': session.organizationId } : {}),
      },
    });
  } catch {
    throw new EsgApiError(0, 'ESG service is unreachable. Check your connection and retry.');
  }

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
    }
    const fallback = {
      401: 'Your session expired or the token is invalid.',
      403: 'You do not have permission for this action.',
      429: retryAfter ? `Too many requests. Please retry in ${retryAfter} seconds.` : 'Too many requests. Please retry shortly.',
      503: 'ESG service is temporarily unavailable. Please retry shortly.',
    }[res.status] || `ESG request failed (${res.status}).`;
    throw new EsgApiError(res.status, detail || fallback, retryAfter, Boolean(detail), res.headers?.get?.('X-Error-Code') || null);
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
