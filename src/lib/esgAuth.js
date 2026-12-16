// OIDC sign-in & zero-friction ephemeral demo mode for the ESG workspace.
// Configure OIDC with NEXT_PUBLIC_OIDC_ISSUER, NEXT_PUBLIC_OIDC_CLIENT_ID and NEXT_PUBLIC_OIDC_AUDIENCE.
// When unauthenticated or unconfigured, an ephemeral demo session is provisioned
// without login/password prompts via the backend (/api/esg/demo/session), strictly
// preserving tenant isolation and segregation of duties.
import { clearEsgSession, setEsgSession } from './esgApi.js';
import { clearAllUserStorage, safeGetItem, safeRemoveItem, safeSetItem } from './safeStorage.js';

const issuer = process.env.NEXT_PUBLIC_OIDC_ISSUER;
const clientId = process.env.NEXT_PUBLIC_OIDC_CLIENT_ID;
const audience = process.env.NEXT_PUBLIC_OIDC_AUDIENCE;
const API_BASE = process.env.NEXT_PUBLIC_FASTAPI_API_URL || 'http://localhost:8000';
const OFFLINE_DEMO_ALLOWED =
  process.env.NODE_ENV !== 'production' || process.env.NEXT_PUBLIC_ALLOW_OFFLINE_DEMO === 'true';

export const isOfflineDemoAllowed = OFFLINE_DEMO_ALLOWED;
export const authConfigured = Boolean(issuer && clientId);
export const DEMO_SESSION_KEY = 'carbonos.esg.demo_session';
const DEMO_SIGNED_OUT_KEY = 'carbonos.esg.demo_signed_out';

export const isDemoSignedOut = () => safeGetItem(DEMO_SIGNED_OUT_KEY, null, 'session') === 'true';
export const resumeDemo = () => safeRemoveItem(DEMO_SIGNED_OUT_KEY, 'session');

export function getStoredDemoSession() {
  const raw = safeGetItem(DEMO_SESSION_KEY, null, 'session');
  if (!raw) return null;
  try {
    const s = JSON.parse(raw);
    if (!s || !s.access_token) return null;
    if (s.expires_at && Math.floor(Date.now() / 1000) > s.expires_at) {
      safeRemoveItem(DEMO_SESSION_KEY, 'session');
      return null;
    }
    return s;
  } catch {
    return null;
  }
}

export function saveDemoSession(sessionData) {
  safeSetItem(DEMO_SESSION_KEY, JSON.stringify(sessionData), 'session');
}

export function clearStoredDemoSession() {
  safeRemoveItem(DEMO_SESSION_KEY, 'session');
}

/** @type {Promise<any> | null} */
let pendingDemoSession = null;

export function createLocalOfflineDemoSession() {
  if (!OFFLINE_DEMO_ALLOWED) {
    return null;
  }
  const demoId = `offline-${Math.random().toString(36).slice(2, 10)}`;
  const tenantId = 'org-demo-bangladesh-benchmark';
  const ownerToken = `demo-offline-owner-${demoId}`;
  const reviewerToken = `demo-offline-reviewer-${demoId}`;
  const expiresAt = Math.floor(Date.now() / 1000) + 7200;

  const sessionData = {
    access_token: ownerToken,
    token: ownerToken,
    token_type: 'bearer',
    expires_in: 7200,
    tenant_id: tenantId,
    organization_id: tenantId,
    organization_name: 'Dhaka Apparel Mills Ltd [SAMPLE DATA]',
    role: 'org_owner',
    reviewer_token: reviewerToken,
    reviewer_role: 'auditor',
    is_demo: true,
    isOfflineDemo: true,
    expires_at: expiresAt,
    active_persona: 'owner',
    personas: {
      owner: {
        sub: `demo-user-${demoId}`,
        role: 'org_owner',
        token: ownerToken,
      },
      reviewer: {
        sub: `demo-user-${demoId}-reviewer`,
        role: 'auditor',
        token: reviewerToken,
      },
    },
    disclaimer: 'DEMO WORKSPACE — SAMPLE DATA / NOT ASSURED. Dual-control approval simulation available via reviewer persona.',
  };
  saveDemoSession(sessionData);
  return sessionData;
}

export async function requestDemoSession() {
  const hasExplicitBackend = Boolean(
    process.env.NEXT_PUBLIC_FASTAPI_API_URL || process.env.NEXT_PUBLIC_E2E_TEST_HOOK === 'true'
  );
  if (!hasExplicitBackend) {
    return createLocalOfflineDemoSession();
  }
  if (pendingDemoSession) {
    return pendingDemoSession;
  }

  pendingDemoSession = (async () => {
    let res;
    try {
      const controller = typeof AbortController !== 'undefined' ? new AbortController() : null;
      const timeout = controller ? setTimeout(() => controller.abort(), 4000) : null;
      // No body and no custom headers: a CORS "simple" request, so the browser skips a preflight round trip.
      res = await fetch(`${API_BASE}/api/esg/demo/session`, {
        method: 'POST',
        signal: controller?.signal,
      }).finally(() => {
        if (timeout) clearTimeout(timeout);
      });
    } catch {
      /** @type {Error & { status?: number, retryAfter?: string | null }} */
      const netErr = new Error('Unable to reach the ESG backend service.');
      netErr.status = 0;
      throw netErr;
    }

    if (!res.ok) {
      const retryAfter = res.headers?.get ? res.headers.get('Retry-After') : null;
      let detail = '';
      try {
        const body = await res.json();
        detail = typeof body.detail === 'string' ? body.detail : '';
      } catch {
        /* non-JSON response */
      }
      const fallbackMsg = res.status === 403
        ? 'Demo sessions are disabled on this deployment.'
        : res.status === 429
          ? (retryAfter ? `Too many demo sessions requested. Retry in ${retryAfter}s.` : 'Too many demo sessions requested. Please wait and retry.')
          : res.status === 503
            ? 'Demo workspace service is temporarily unavailable. Please retry shortly.'
            : `Unable to start demo session (HTTP ${res.status}).`;
      /** @type {Error & { status?: number, retryAfter?: string | null }} */
      const err = new Error(detail || fallbackMsg);
      err.status = res.status;
      err.retryAfter = retryAfter;
      throw err;
    }

    const data = await res.json();
    if (!data || typeof data.access_token !== 'string' || !data.access_token.trim() || typeof data.tenant_id !== 'string' || !data.tenant_id.trim()) {
      /** @type {Error & { status?: number }} */
      const malformedErr = new Error('Malformed demo session payload received from ESG backend.');
      malformedErr.status = 502;
      throw malformedErr;
    }

    const sessionData = {
      ...data,
      active_persona: 'owner',
      expires_at: Math.floor(Date.now() / 1000) + (data.expires_in || 3600),
    };
    saveDemoSession(sessionData);
    return sessionData;
  })().finally(() => {
    pendingDemoSession = null;
  });

  return pendingDemoSession;
}

export async function resetDemoSession() {
  const current = getStoredDemoSession();
  if (current?.isOfflineDemo) {
    clearStoredDemoSession();
    const newSession = createLocalOfflineDemoSession();
    if (newSession) {
      setEsgSession({ token: newSession.access_token, organizationId: newSession.tenant_id });
    }
    return newSession;
  }
  const token = current?.access_token;
  if (token) {
    try {
      const res = await fetch(`${API_BASE}/api/esg/demo/reset`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
      });
      if (res.ok) {
        const fresh = await res.json();
        const sessionData = {
          ...fresh,
          active_persona: 'owner',
          expires_at: Math.floor(Date.now() / 1000) + (fresh.expires_in || 3600),
        };
        saveDemoSession(sessionData);
        setEsgSession({ token: sessionData.access_token, organizationId: sessionData.tenant_id });
        return sessionData;
      }
    } catch {
      // fallback to requesting a new session if reset fails
    }
  }
  const newSession = await requestDemoSession();
  if (newSession) {
    setEsgSession({ token: newSession.access_token, organizationId: newSession.tenant_id });
  }
  return newSession;
}

export function switchDemoPersona(personaName) {
  const session = getStoredDemoSession();
  if (!session || !session.personas || !session.personas[personaName]) {
    throw new Error(`Invalid persona '${personaName}' or no active demo session.`);
  }
  session.active_persona = personaName;
  saveDemoSession(session);
  const personaToken = session.personas[personaName].token;
  setEsgSession({ token: personaToken, organizationId: session.tenant_id });
  return session;
}

export function isDemoActive() {
  return Boolean(getStoredDemoSession());
}

/** @type {any} */
let manager = null;
/** @type {Promise<any> | null} */
let managerPromise = null;
// Dynamically import oidc-client-ts only when OIDC is configured, keeping ~28 KB gz out of demo/unconfigured loads.
async function getManager() {
  if (!authConfigured || typeof window === 'undefined') return null;
  if (manager) return manager;
  if (!managerPromise) {
    managerPromise = import('oidc-client-ts').then(({ UserManager, WebStorageStateStore }) => {
      manager = new UserManager({
        authority: issuer,
        client_id: clientId,
        redirect_uri: `${window.location.origin}/platform/esg/callback`,
        post_logout_redirect_uri: `${window.location.origin}/platform/esg`,
        response_type: 'code',
        scope: 'openid profile email',
        extraQueryParams: audience ? { audience } : {},
        userStore: new WebStorageStateStore({ store: window.sessionStorage }),
        automaticSilentRenew: true,
      });
      manager.events.addUserLoaded((user) => {
        clearStoredDemoSession();
        setEsgSession({ token: user.access_token });
      });
      manager.events.addUserSignedOut(() => clearEsgSession());
      return manager;
    }).catch((err) => {
      managerPromise = null;
      throw err;
    });
  }
  return managerPromise;
}

// Returns {name, email, isDemo, activePersona, demoSession} of the signed-in user, or null.
export async function loadSession() {
  // Test-only hook, compiled out of production builds
  const e2eToken = typeof window !== 'undefined' ? /** @type {any} */ (window).__ESG_E2E_TOKEN__ : null;
  if (typeof window !== 'undefined' && process.env.NEXT_PUBLIC_E2E_TEST_HOOK === 'true' && e2eToken) {
    setEsgSession({ token: e2eToken });
    return { name: 'E2E test user', email: null, isDemo: false };
  }

  // 1. Real OIDC user if active
  const m = await getManager();
  if (m) {
    try {
      const user = await m.getUser();
      if (user && !user.expired) {
        clearStoredDemoSession();
        setEsgSession({ token: user.access_token });
        return {
          name: user.profile.name || user.profile.email || user.profile.sub,
          email: user.profile.email || null,
          isDemo: false,
        };
      }
    } catch {
      /* ignore and fall through to demo session */
    }
  }

  // 2. Demo session in sessionStorage
  if (isDemoSignedOut()) return null;
  let demo = getStoredDemoSession();
  if (!demo) {
    // [COMMENTED OUT FOR PERSONAL REFERENCE — let bootstrap errors propagate to UI instead of silently mocking]
    // try {
    //   demo = await requestDemoSession();
    // } catch (err) {
    //   console.warn('Could not auto-provision remote ESG demo session:', err);
    //   demo = createLocalOfflineDemoSession();
    //   if (demo) saveDemoSession(demo);
    // }
    demo = await requestDemoSession();
  }

  if (demo) {
    const activePersona = demo.active_persona || 'owner';
    const activeToken = demo.personas?.[activePersona]?.token || demo.access_token;
    setEsgSession({ token: activeToken, organizationId: demo.tenant_id });
    const personaLabel = activePersona === 'reviewer' ? 'Demo Auditor (Reviewer)' : 'Demo Manager (Owner)';
    return {
      name: `${personaLabel}`,
      email: null,
      isDemo: true,
      isOfflineDemo: Boolean(demo.isOfflineDemo),
      activePersona,
      demoSession: demo,
    };
  }

  // [COMMENTED OUT FOR PERSONAL REFERENCE — explicit offline launch only when backend absent or user chooses it]
  // demo = createLocalOfflineDemoSession();
  // if (!demo) {
  //   return null;
  // }
  // saveDemoSession(demo);
  // setEsgSession({ token: demo.access_token, organizationId: demo.tenant_id });
  // return {
  //   name: 'Demo Manager (Owner)',
  //   email: null,
  //   isDemo: true,
  //   isOfflineDemo: true,
  //   activePersona: 'owner',
  //   demoSession: demo,
  // };
  return null;
}

export const signIn = async () => {
  const m = await getManager();
  return m?.signinRedirect();
};

export async function signOut() {
  clearStoredDemoSession();
  clearEsgSession();
  clearAllUserStorage();
  const m = await getManager();
  if (m) {
    try {
      await m.signoutRedirect();
      return;
    } catch {
      /* ignore */
    }
  }
  safeSetItem(DEMO_SIGNED_OUT_KEY, 'true', 'session');
  if (typeof window !== 'undefined') {
    window.location.href = '/platform/esg';
  }
}

export const completeSignIn = async () => {
  const m = await getManager();
  if (!m) {
    return Promise.reject(new Error('OIDC authentication is not configured for this environment.'));
  }
  return m.signinRedirectCallback();
};

