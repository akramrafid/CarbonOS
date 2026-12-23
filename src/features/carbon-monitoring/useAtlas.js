import { useCallback, useEffect, useRef, useState } from 'react';
import { API_CONNECTION_STATES, probeBackendHealth, resolveFastApiBaseUrl } from '../../lib/apiClient';
import { authFetch, getAuthHeaders, getSessionIdentity } from './constants/geoUtils';
import { parseAnalysisJob, runServerAnalysis } from './constants/analysisContract';

const boundsOf = (points) => {
  const lats = points.map((p) => p[0]);
  const lngs = points.map((p) => p[1]);
  return [[Math.min(...lats), Math.min(...lngs)], [Math.max(...lats), Math.max(...lngs)]];
};

// Why there is no figure, as a key of ATLAS_TEXT.states.
const stateOf = (status) => {
  if (status === 401 || status === 403) return 'unauthorized';
  if (status === 429) return 'busy';
  if (status === 503) return 'noObservation';
  return status >= 500 || status === 0 ? 'unavailable' : 'failed';
};

/** The outer ring of a job's polygon as [lat, lng] points, or null. */
function jobPoints(job) {
  try {
    const shape = JSON.parse(job.polygon_geojson);
    const ring = (shape.type === 'Feature' ? shape.geometry : shape).coordinates[0];
    return ring.slice(0, -1).map(([lng, lat]) => [lat, lng]);
  } catch {
    return null;
  }
}

/**
 * State of the Climate Atlas. Every figure comes from the authenticated analysis API; when it is absent, refuses or
 * fails, the state says so and holds no figures.
 */
export function useAtlas() {
  const base = resolveFastApiBaseUrl();
  const [connection, setConnection] = useState(base ? 'connecting' : 'offline');
  const [points, setPoints] = useState([]);
  const [bounds, setBounds] = useState([[20.7, 88.0], [26.6, 92.7]]);
  const [history, setHistory] = useState([]);
  const [job, setJob] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [analysis, setAnalysis] = useState({ state: 'idle' });
  const [pixel, setPixel] = useState(null);
  const run = useRef({ controller: null, seq: 0 });
  const pixelSeq = useRef(0);

  const read = useCallback(async (path) => {
    try {
      const res = await authFetch(`${base}${path}`, { signal: AbortSignal.timeout(8000) });
      return res.ok ? await res.json() : null;
    } catch {
      return null;
    }
  }, [base]);

  const loadAlerts = useCallback(async () => {
    const body = await read('/api/carbon/alerts');
    if (Array.isArray(body)) setAlerts(body);
  }, [read]);

  const showJob = useCallback((next) => {
    run.current.seq += 1;
    setAnalysis({ state: 'idle' });
    setJob(next);
    const ring = jobPoints(next);
    if (ring) {
      setPoints(ring);
      setBounds(boundsOf(ring));
    }
  }, []);

  useEffect(() => {
    if (!base) return undefined;
    let live = true;
    (async () => {
      const probe = await probeBackendHealth(base, 3000);
      if (!live) return;
      if (probe.state !== API_CONNECTION_STATES.CONNECTED) return setConnection('offline');
      if (!getAuthHeaders().Authorization) return setConnection('signIn');
      const body = await read('/api/carbon/history');
      if (!live) return;
      if (!body) return setConnection('offline');
      setConnection('connected');
      const jobs = (body.items || []).map((item) => parseAnalysisJob(item)).filter((p) => p.ok).map((p) => p.job);
      setHistory(jobs);
      if (jobs[0] && run.current.seq === 0) showJob(jobs[0]); // unless a place was chosen meanwhile
      loadAlerts();
    })();
    return () => { live = false; };
  }, [base, read, loadAlerts, showJob]);

  useEffect(() => {
    const current = run.current;
    return () => current.controller?.abort();
  }, []);

  const analyse = async ({ name, start, end, layer }) => {
    run.current.controller?.abort();
    const controller = new AbortController();
    const seq = ++run.current.seq;
    run.current.controller = controller;
    const session = getSessionIdentity();
    const formData = new FormData();
    formData.append('polygon_geojson', JSON.stringify({ type: 'Polygon', coordinates: [[...points, points[0]].map(([lat, lng]) => [lng, lat])] }));
    formData.append('start_date', start);
    formData.append('end_date', end);
    formData.append('analysis_type', layer);
    formData.append('project_name', name);
    setAnalysis({ state: 'running' });
    const outcome = await runServerAnalysis({ fetchImpl: authFetch, baseUrl: base, formData, projectName: name, signal: controller.signal });
    // A newer request, or a different signed-in user, makes this answer stale.
    if (run.current.seq !== seq) return false;
    if (outcome.state !== 'completed' || getSessionIdentity() !== session) {
      setAnalysis({ state: outcome.state === 'completed' ? 'cancelled' : outcome.state });
      return false;
    }
    setAnalysis({ state: 'completed' });
    setHistory((prev) => [outcome.job, ...prev.filter((j) => j.id !== outcome.job.id)]);
    setJob(outcome.job);
    return outcome.job;
  };

  const inspect = useCallback(async (lat, lng) => {
    const seq = ++pixelSeq.current;
    const at = { lat: lat.toFixed(5), lng: lng.toFixed(5) };
    if (connection !== 'connected') return setPixel({ ...at, state: 'none', reason: null });
    setPixel({ ...at, state: 'loading' });
    let next;
    try {
      const res = await authFetch(`${base}/api/carbon/pixel-inspect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ lat, lng }),
        signal: AbortSignal.timeout(30000),
      });
      next = res.ok ? { ...at, state: 'ready', data: await res.json() } : { ...at, state: 'none', reason: stateOf(res.status) };
    } catch {
      next = { ...at, state: 'none', reason: 'unavailable' };
    }
    if (pixelSeq.current === seq) setPixel(next);
  }, [base, connection]);

  const uploadBoundary = async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await authFetch(`${base}/api/carbon/boundary/upload`, { method: 'POST', body: formData });
      const body = await res.json();
      if (!res.ok) return setAnalysis({ state: 'badBoundary' });
      const ring = body.polygon.coordinates[0].slice(0, -1).map(([lng, lat]) => [lat, lng]);
      setPoints(ring);
      setBounds(boundsOf(ring));
      setAnalysis({ state: 'idle' });
    } catch {
      setAnalysis({ state: 'unavailable' });
    }
  };

  const resolveAlert = async (id) => {
    const res = await authFetch(`${base}/api/carbon/alerts/resolve/${encodeURIComponent(id)}`, { method: 'POST' }).catch(() => null);
    if (res?.ok) await loadAlerts();
    return Boolean(res?.ok);
  };

  /** Another place: a result, a request or a message of the previous one never stays beside it. */
  const clearPlace = () => {
    run.current.controller?.abort();
    run.current.seq += 1;
    setAnalysis({ state: 'idle' });
    setJob(null);
    setPoints([]);
  };

  const showOutline = (ring) => {
    clearPlace();
    setPoints(ring);
    setBounds(boundsOf(ring));
  };

  return { connection, points, setPoints, bounds, history, job, showJob, alerts, analysis, pixel, analyse, inspect, uploadBoundary, resolveAlert, showOutline, clearPlace };
}
