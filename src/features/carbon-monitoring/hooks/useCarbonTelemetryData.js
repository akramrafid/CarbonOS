import { useState, useEffect, useRef } from 'react';
import {
  FASTAPI_API_URL,
  SUNDARBANS_RESERVE,
  CHT_RESERVE,
  authFetch,
  getSessionIdentity,
  calculateGeodesicMetrics,
  getBangladeshEcoZone
} from '../constants';
import { resolveFastApiBaseUrl } from '../../../lib/apiClient';
import {
  EMPTY_DASHBOARD,
  parseDashboard,
  parseAnalysisJob,
  dashboardFromJob,
  describeAnalysisMethod,
  runServerAnalysis
} from '../constants/analysisContract';
import { buildBrowserEstimate } from '../constants/browserEstimate';

const READ_TIMEOUT_MS = 4000;

async function readEndpoint(path) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), READ_TIMEOUT_MS);
  try {
    const res = await authFetch(`${FASTAPI_API_URL}${path}`, { signal: controller.signal });
    if (!res.ok) return { ok: false, detail: `HTTP ${res.status}` };
    return { ok: true, body: await res.json() };
  } catch (err) {
    return { ok: false, detail: err?.name === 'AbortError' ? 'timed out' : 'unreachable' };
  } finally {
    clearTimeout(timer);
  }
}

export const useCarbonTelemetryData = ({ mapState, showToast }) => {
  const [selectedMetric, setSelectedMetric] = useState('ndvi');
  const [selectedHorizon, setSelectedHorizon] = useState('all');
  const [hoveredQuarter, setHoveredQuarter] = useState(null);
  const [activeTab, setActiveTab] = useState('dashboard');

  const [loadingDashboard, setLoadingDashboard] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [loadingAlerts, setLoadingAlerts] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);

  // Nothing is shown as a result until the server reports one: no sample figures stand in.
  const [dashboardData, setDashboardData] = useState(EMPTY_DASHBOARD);
  const [dashboardStatus, setDashboardStatus] = useState({ state: 'not_loaded', detail: null });
  const [analysisHistory, setAnalysisHistory] = useState([]);
  const [activeAlerts, setActiveAlerts] = useState([]);
  const [selectedJob, setSelectedJob] = useState(null);
  const [analysisStatus, setAnalysisStatus] = useState({ state: 'idle', detail: null, jobId: null });

  const requestRef = useRef({ seq: 0, controller: null, areaKey: null });

  useEffect(() => () => requestRef.current.controller?.abort(), []);

  // A new boundary makes any in-flight analysis stale: cancel it rather than let it overwrite the new area.
  useEffect(() => {
    const current = requestRef.current;
    if (current.controller && current.areaKey !== JSON.stringify(mapState.drawPoints)) {
      current.controller.abort();
      current.controller = null;
    }
  }, [mapState.drawPoints]);

  const fetchDashboardStats = async () => {
    const res = await readEndpoint('/api/carbon/dashboard');
    if (!res.ok) {
      setDashboardStatus({ state: 'unavailable', detail: res.detail });
      return;
    }
    const parsed = parseDashboard(res.body);
    if (!parsed.ok) {
      setDashboardStatus({ state: 'malformed', detail: parsed.detail });
      return;
    }
    // A result from this session's own analysis is newer than a summary that was requested before it.
    if (requestRef.current.seq > 0) return;
    setDashboardData(parsed.dashboard);
    setDashboardStatus({ state: 'loaded', detail: null });
  };

  const fetchHistory = async () => {
    const res = await readEndpoint('/api/carbon/history');
    if (!res.ok || !Array.isArray(res.body?.items)) return;
    const jobs = res.body.items.map((item) => parseAnalysisJob(item)).filter((p) => p.ok).map((p) => p.job);
    // Merge, so a job this session just completed is not dropped by an older history response.
    setAnalysisHistory((prev) => {
      const fetched = new Set(jobs.map((j) => j.id));
      return [...prev.filter((j) => !fetched.has(j.id)), ...jobs];
    });
    if (jobs.length > 0 && requestRef.current.seq === 0) {
      setSelectedJob((current) => current ?? jobs[0]);
      mapState.setMapBounds(mapState.getJobBounds(jobs[0]));
    }
  };

  const fetchAlerts = async () => {
    const res = await readEndpoint('/api/carbon/alerts');
    if (res.ok && Array.isArray(res.body)) setActiveAlerts(res.body);
  };

  /** The boundary to analyse, falling back to a reference reserve when none is drawn. */
  const resolveBoundary = () => {
    let points = mapState.drawPoints;
    const usedReferenceBoundary = !points || points.length < 3;
    if (usedReferenceBoundary) {
      const name = mapState.projectName.toLowerCase();
      points = name.includes('cht') || name.includes('hill') ? CHT_RESERVE : SUNDARBANS_RESERVE;
    }
    const geoMetrics = calculateGeodesicMetrics(points);
    const lats = points.map((c) => c[0]);
    const lngs = points.map((c) => c[1]);
    return {
      points,
      usedReferenceBoundary,
      geoMetrics,
      polygon: { type: 'Polygon', coordinates: [[...points, points[0]].map((c) => [c[1], c[0]])] },
      bounds: [[Math.min(...lats), Math.min(...lngs)], [Math.max(...lats), Math.max(...lngs)]],
    };
  };

  const referenceNote = (boundary) =>
    boundary.usedReferenceBoundary ? ' No boundary was drawn, so the reference reserve boundary was used.' : '';

  /** Submit the boundary to the server pipeline and show only what the server returns. */
  const handleRunAnalysis = async () => {
    const baseUrl = resolveFastApiBaseUrl();
    if (!baseUrl) {
      setAnalysisStatus({ state: 'unavailable', detail: 'No analysis server is configured for this deployment.', jobId: null });
      showToast('Server analysis is unavailable: no analysis server is configured. No figures were produced.', 'error');
      return;
    }
    const boundary = resolveBoundary();
    if (!(boundary.geoMetrics.areaHa > 0)) {
      showToast('The polygon has no area. Draw a boundary with at least three distinct points.', 'error');
      return;
    }

    requestRef.current.controller?.abort();
    const controller = new AbortController();
    const seq = requestRef.current.seq + 1;
    const areaKey = JSON.stringify(boundary.points);
    requestRef.current = { seq, controller, areaKey };
    if (boundary.usedReferenceBoundary) mapState.setDrawPoints(boundary.points);
    const sessionKey = getSessionIdentity();

    const formData = new FormData();
    formData.append('polygon_geojson', JSON.stringify(boundary.polygon));
    formData.append('start_date', mapState.startDate);
    formData.append('end_date', mapState.endDate);
    formData.append('analysis_type', mapState.activeLayer);
    formData.append('project_name', mapState.projectName);

    setAnalyzing(true);
    setAnalysisStatus({ state: 'running', detail: null, jobId: null });
    const outcome = await runServerAnalysis({
      fetchImpl: authFetch,
      baseUrl,
      formData,
      projectName: mapState.projectName,
      signal: controller.signal,
    });

    // A newer request owns the UI now; this answer is stale.
    if (requestRef.current.seq !== seq) return;
    requestRef.current.controller = null;
    setAnalyzing(false);
    mapState.setIsDrawing(false);

    if (outcome.state === 'completed' && getSessionIdentity() !== sessionKey) {
      setAnalysisStatus({ state: 'cancelled', detail: 'The session changed while the analysis ran; its result was not shown.', jobId: outcome.job.id });
      return;
    }
    if (outcome.state !== 'completed') {
      setAnalysisStatus({ state: outcome.state, detail: outcome.detail, jobId: outcome.jobId ?? null });
      if (outcome.state !== 'cancelled') showToast(outcome.detail, 'error');
      return;
    }

    const job = { ...outcome.job, bounds: boundary.bounds };
    setAnalysisStatus({ state: 'completed', detail: null, jobId: job.id });
    setAnalysisHistory((prev) => [job, ...prev.filter((j) => j.id !== job.id)]);
    setSelectedJob(job);
    setDashboardData(dashboardFromJob(job));
    setDashboardStatus({ state: 'loaded', detail: null });
    mapState.setMapBounds(boundary.bounds);
    setActiveTab('map');
    showToast(`${describeAnalysisMethod(job).label}.${referenceNote(boundary)}`, 'success');
  };

  /** A labelled browser default-factor estimate, kept apart from server results, history and dashboard totals. */
  const handleRunEstimate = () => {
    const boundary = resolveBoundary();
    if (!(boundary.geoMetrics.areaHa > 0)) {
      showToast('The polygon has no area. Draw a boundary with at least three distinct points.', 'error');
      return;
    }
    if (boundary.usedReferenceBoundary) mapState.setDrawPoints(boundary.points);
    const ecoZone = getBangladeshEcoZone(boundary.geoMetrics.centroid[0], boundary.geoMetrics.centroid[1]);
    const estimate = buildBrowserEstimate({
      ecoZone,
      areaHa: boundary.geoMetrics.areaHa,
      request: {
        project_name: mapState.projectName,
        analysis_type: mapState.activeLayer,
        start_date: mapState.startDate,
        end_date: mapState.endDate,
        polygon_geojson: JSON.stringify(boundary.polygon),
        bounds: boundary.bounds,
      },
    });
    mapState.setIsDrawing(false);
    setSelectedJob(estimate);
    mapState.setMapBounds(boundary.bounds);
    setActiveTab('map');
    showToast(
      `Browser default-factor estimate (not a measurement): ${boundary.geoMetrics.areaHa} ha in ${ecoZone.zone}, ${estimate.result.carbon_agb_tc_ha} tC/ha above-ground. No satellite data was used.${referenceNote(boundary)}`,
      'success',
    );
  };

  const handleResolveAlert = async (id) => {
    try {
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/alerts/resolve/${id}`, {
        method: 'POST'
      });
      if (res.ok) {
        fetchAlerts();
      } else {
        showToast(`The alert could not be resolved (HTTP ${res.status}).`, 'error');
      }
    } catch {
      showToast('The alert service could not be reached; the alert was not resolved.', 'error');
    }
  };

  const triggerReportDownload = (jobId, format) => {
    window.open(`${FASTAPI_API_URL}/api/carbon/report/${encodeURIComponent(jobId)}?format=${encodeURIComponent(format)}`);
  };

  return {
    selectedMetric, setSelectedMetric,
    selectedHorizon, setSelectedHorizon,
    hoveredQuarter, setHoveredQuarter,
    activeTab, setActiveTab,
    loadingDashboard, setLoadingDashboard,
    loadingHistory, setLoadingHistory,
    loadingAlerts, setLoadingAlerts,
    analyzing, setAnalyzing,
    dashboardData, setDashboardData,
    dashboardStatus,
    analysisStatus,
    analysisHistory, setAnalysisHistory,
    activeAlerts, setActiveAlerts,
    selectedJob, setSelectedJob,
    fetchDashboardStats,
    fetchHistory,
    fetchAlerts,
    handleRunAnalysis,
    handleRunEstimate,
    handleResolveAlert,
    triggerReportDownload
  };
};
