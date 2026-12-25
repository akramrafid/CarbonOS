import { safeGetItem } from '../../../lib/safeStorage.js';
import { resolveFastApiBaseUrl } from '../../../lib/apiClient.js';

export const FASTAPI_API_URL = resolveFastApiBaseUrl() || 'http://localhost:8000';

export const getAuthHeaders = () => {
  let token = null;
  try {
    const raw = safeGetItem('carbonos.esg.demo_session', null, 'session');
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed?.access_token) token = parsed.access_token;
    }
  } catch {}
  if (!token) {
    token = safeGetItem('carbonos_jwt') || safeGetItem('token', null, 'session') || safeGetItem('token');
  }
  return token ? { Authorization: `Bearer ${token}` } : {};
};

/**
 * Who requests run as: the token's subject (the server maps it to the organisation), so a refreshed token for the
 * same user is the same session. Decoded only to compare sessions, never trusted for access decisions.
 */
export const getSessionIdentity = () => {
  const auth = getAuthHeaders().Authorization;
  if (!auth) return 'anonymous';
  try {
    const part = auth.replace(/^Bearer\s+/, '').split('.')[1];
    const payload = JSON.parse(atob(part.replace(/-/g, '+').replace(/_/g, '/')));
    return typeof payload.sub === 'string' && payload.sub ? `sub:${payload.sub}` : auth;
  } catch {
    return auth;
  }
};

function isTrustedAuthTarget(url) {
  if (typeof url !== 'string' || !url) return false;
  if (url.startsWith('/')) return true;
  try {
    const target = new URL(url, typeof window !== 'undefined' ? window.location.origin : 'http://localhost:3000');
    const apiOrigin = new URL(FASTAPI_API_URL, typeof window !== 'undefined' ? window.location.origin : 'http://localhost:3000').origin;
    const pageOrigin = typeof window !== 'undefined' ? window.location.origin : '';
    return target.origin === apiOrigin || (pageOrigin && target.origin === pageOrigin);
  } catch {
    return false;
  }
}

export const authFetch = (url, options = {}) => {
  const explicitBase = resolveFastApiBaseUrl();
  if (!explicitBase && typeof url === 'string' && url.startsWith('http://localhost:8000')) {
    return Promise.resolve({
      ok: false,
      status: 503,
      json: async () => ({}),
      text: async () => ''
    });
  }
  const authHdrs = isTrustedAuthTarget(url) ? getAuthHeaders() : {};
  const headers = {
    ...authHdrs,
    ...(options.headers || {})
  };
  return fetch(url, { ...options, headers });
};

// Geodesic Area & Perimeter calculation on WGS84 ellipsoid
export const calculateGeodesicMetrics = (coords) => {
  if (!coords || coords.length < 3) {
    return { areaHa: 0, areaAcres: 0, perimeterKm: 0, centroid: [0, 0] };
  }
  const R = 6378137; // Earth's mean equatorial radius in meters
  let total = 0;
  let perimeterMeters = 0;
  let sumLat = 0;
  let sumLng = 0;
  const len = coords.length;

  for (let i = 0; i < len; i++) {
    const p1 = coords[i];
    const p2 = coords[(i + 1) % len];
    sumLat += p1[0];
    sumLng += p1[1];

    const lat1 = (p1[0] * Math.PI) / 180;
    const lat2 = (p2[0] * Math.PI) / 180;
    const lng1 = (p1[1] * Math.PI) / 180;
    const lng2 = (p2[1] * Math.PI) / 180;

    let dLng = lng2 - lng1;
    if (dLng > Math.PI) dLng -= 2 * Math.PI;
    if (dLng < -Math.PI) dLng += 2 * Math.PI;

    total += dLng * (Math.sin(lat1) + Math.sin(lat2));

    // Haversine perimeter distance
    const dLat = lat2 - lat1;
    const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
              Math.cos(lat1) * Math.cos(lat2) *
              Math.sin(dLng / 2) * Math.sin(dLng / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    perimeterMeters += R * c;
  }

  const areaSqM = Math.abs((total * R * R) / 2.0);
  const areaHa = areaSqM / 10000;
  const areaAcres = areaHa * 2.47105;
  const perimeterKm = perimeterMeters / 1000;
  const centroid = [sumLat / len, sumLng / len];

  return {
    areaSqM,
    areaHa: Number(areaHa.toFixed(2)),
    areaAcres: Number(areaAcres.toFixed(2)),
    perimeterKm: Number(perimeterKm.toFixed(2)),
    centroid
  };
};

// Rough outlines for trying the map, drawn by hand. Not official reserve boundaries.
export const SUNDARBANS_RESERVE = [
  [22.45, 89.02],
  [22.42, 89.25],
  [22.50, 89.50],
  [22.45, 89.82],
  [22.15, 89.85],
  [21.75, 89.80],
  [21.65, 89.30],
  [21.80, 89.05]
];

export const CHT_RESERVE = [
  [23.70, 92.15],
  [23.55, 92.40],
  [22.80, 92.50],
  [21.85, 92.65],
  [21.55, 92.20],
  [21.80, 92.05],
  [22.45, 91.95],
  [23.10, 91.80],
  [23.50, 91.95]
];

/** Ray-casting point-in-polygon test. `ring` holds [lat, lng] vertices. */
export const pointInRing = (lng, lat, ring) => {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [yi, xi] = ring[i];
    const [yj, xj] = ring[j];
    if (yi > lat !== yj > lat && lng < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
