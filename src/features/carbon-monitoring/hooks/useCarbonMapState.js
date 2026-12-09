import { useState, useEffect, useRef, useCallback } from 'react';
import {
  FASTAPI_API_URL,
  SUNDARBANS_RESERVE,
  authFetch,
  getAuthHeaders,
  getBangladeshEcoZone
} from '../constants';
import { resolveFastApiBaseUrl } from '../../../lib/apiClient';
import { safeGetItem, safeSetItem } from '../../../lib/safeStorage';
import { describePixelUnavailable } from '../constants/pixelAvailability';

const DEMO_SESSION_KEY = 'carbonos.esg.demo_session';

async function ensureCarbonReadHeaders(apiBase) {
  const existing = getAuthHeaders();
  if (existing.Authorization || !apiBase) return existing;
  try {
    const res = await fetch(`${apiBase}/api/esg/demo/session`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });
    if (res.ok) {
      const data = await res.json();
      if (data?.access_token) {
        safeSetItem(DEMO_SESSION_KEY, JSON.stringify(data), 'session');
        return { Authorization: `Bearer ${data.access_token}` };
      }
    }
  } catch {
    // External backend unavailable; Next.js server route will query Copernicus CDSE directly
  }
  return {};
}

export const useCarbonMapState = ({ selectedJob, showToast }) => {
  const [mapCenter, setMapCenter] = useState([22.15, 89.50]);
  const [mapZoom, setMapZoom] = useState(8);
  const [mapBounds, setMapBounds] = useState([[21.65, 89.02], [22.50, 89.85]]);
  const [basemap, setBasemap] = useState('satellite');
  const [activeLayer, setActiveLayer] = useState('ndvi');

  const [storedLocations, setStoredLocations] = useState(() => {
    try {
      const saved = safeGetItem('carbonzero_stored_locations') || safeGetItem('carbonos_stored_locations');
      const parsed = saved ? JSON.parse(saved) : [];
      // Older builds stored synthetic "offline fallback" pixels; they are not observations, so drop them.
      return Array.isArray(parsed) ? parsed.filter((loc) => loc?.eoPixelVerified === true) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    safeSetItem('carbonzero_stored_locations', JSON.stringify(storedLocations));
  }, [storedLocations]);

  const [isDrawing, setIsDrawing] = useState(false);
  const [drawPoints, setDrawPoints] = useState(SUNDARBANS_RESERVE);

  const [searchQuery, setSearchQuery] = useState('');
  const [projectName, setProjectName] = useState('Sundarbans Forest Block B');
  const [startDate, setStartDate] = useState('2026-01-01');
  const [endDate, setEndDate] = useState('2026-06-01');
  const [cloudCeiling, setCloudCeiling] = useState(20);
  const [ecoZonePreset, setEcoZonePreset] = useState('sundarbans');

  const [hoverCoords, setHoverCoords] = useState({ lat: 22.15, lng: 89.50 });
  const [inspectedPixel, setInspectedPixel] = useState({
    lat: "22.25000",
    lng: "89.50000",
    name: "Querying Copernicus CDSE (Sentinel-2 L2A & Sentinel-1 GRD)...",
    region: "Sundarbans Mangrove Reserve, Khulna Division",
    ndvi: "...",
    evi: null,
    ndwi: null,
    biomass: "...",
    carbon: "...",
    confidence: "Fetching live Copernicus EO...",
    timestamp: "",
    forestType: "Resolving stratum...",
    dataSource: "loading",
    eoPixelVerified: false,
    satelliteSources: "Copernicus Data Space Ecosystem (CDSE)",
    s2SceneIds: [],
    acquisitionDate: null,
    validPixelCount: null,
    vvDb: null,
    vhDb: null,
  });
  const pixelReqSeqRef = useRef(0);

  const getJobBounds = (job) => {
    if (!job) return null;
    if (job.bounds) return job.bounds;
    if (job.polygon_geojson) {
      try {
        const poly = typeof job.polygon_geojson === 'string' 
          ? JSON.parse(job.polygon_geojson) 
          : job.polygon_geojson;
        
        let coords = [];
        if (poly.type === "Polygon") {
          coords = poly.coordinates[0];
        } else if (poly.type === "Feature") {
          coords = poly.geometry.coordinates[0];
        }

        if (coords && coords.length > 0) {
          const lats = coords.map(c => c[1]);
          const lngs = coords.map(c => c[0]);
          return [
            [Math.min(...lats), Math.min(...lngs)],
            [Math.max(...lats), Math.max(...lngs)]
          ];
        }
      } catch (e) {
        console.error("Failed to parse bounds from geojson", e);
      }
    }
    return [[22.2, 89.4], [22.4, 89.8]];
  };

  useEffect(() => {
    if (drawPoints.length >= 1 && drawPoints !== SUNDARBANS_RESERVE) {
      const avgLat = drawPoints.reduce((sum, p) => sum + p[0], 0) / drawPoints.length;
      const avgLng = drawPoints.reduce((sum, p) => sum + p[1], 0) / drawPoints.length;
      const eco = getBangladeshEcoZone(avgLat, avgLng);
      if (eco?.zone) {
        setProjectName(`${eco.zone} Carbon Project`);
      }
    }
  }, [drawPoints]);

  const handleCoordsSearch = async () => {
    if (!searchQuery.trim()) return;

    const parts = searchQuery.split(',');
    if (parts.length === 2) {
      const lat = parseFloat(parts[0].trim());
      const lng = parseFloat(parts[1].trim());
      if (!isNaN(lat) && !isNaN(lng)) {
        setMapCenter([lat, lng]);
        setMapZoom(12);
        setMapBounds([[lat - 0.02, lng - 0.02], [lat + 0.02, lng + 0.02]]);
        handlePixelClick(lat, lng);
        return;
      }
    }

    try {
      const query = encodeURIComponent(searchQuery.trim());
      const res = await fetch(`https://nominatim.openstreetmap.org/search?format=json&q=${query}&limit=1&addressdetails=1`);
      if (res.ok) {
        const data = await res.json();
        if (data && data.length > 0) {
          const lat = parseFloat(data[0].lat);
          const lon = parseFloat(data[0].lon);
          setMapCenter([lat, lon]);
          setMapZoom(12);
          setMapBounds([[lat - 0.02, lon - 0.02], [lat + 0.02, lon + 0.02]]);
          handlePixelClick(lat, lon);
        } else {
          showToast(`Could not find location: "${searchQuery}"`, "error");
        }
      } else {
        showToast("Geocoding search service is currently offline.", "error");
      }
    } catch (e) {
      console.error(e);
      showToast("Error resolving search query.", "error");
    }
  };

  const handlePixelClick = useCallback(async (lat, lng, options = {}) => {
    const { storeInRegistry = true } = options;
    const parsedLat = typeof lat === 'number' ? lat : parseFloat(lat);
    const parsedLng = typeof lng === 'number' ? lng : parseFloat(lng);
    if (isNaN(parsedLat) || isNaN(parsedLng)) return;

    const reqSeq = ++pixelReqSeqRef.current;
    const latStr = parsedLat.toFixed(5);
    const lngStr = parsedLng.toFixed(5);

    setInspectedPixel({
      lat: latStr,
      lng: lngStr,
      name: "Querying Copernicus CDSE & geocoding...",
      region: "Contacting Copernicus Sentinel-2/1...",
      ndvi: "...",
      evi: null,
      ndwi: null,
      biomass: "...",
      carbon: "...",
      confidence: "Fetching live Copernicus EO...",
      forestType: "Classifying...",
      dataSource: "loading",
      eoPixelVerified: false,
      satelliteSources: "Copernicus Data Space Ecosystem (CDSE)",
      s2SceneIds: [],
      acquisitionDate: null,
      validPixelCount: null,
      vvDb: null,
      vhDb: null,
    });

    const ecoZone = getBangladeshEcoZone(parsedLat, parsedLng);
    const activeJob = selectedJob && 'current' in selectedJob ? selectedJob.current : selectedJob;
    const apiBase = resolveFastApiBaseUrl() || '';

    const fetchCopernicusPixel = async () => {
      const bodyPayload = JSON.stringify({
        lat: parsedLat,
        lng: parsedLng,
        job_id: activeJob?.id || null,
      });

      // 1. If an explicit external FastAPI URL is configured, try it first
      if (apiBase) {
        try {
          let authHdrs = await ensureCarbonReadHeaders(apiBase);
          let res = await fetch(`${apiBase}/api/carbon/pixel-inspect`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', ...authHdrs },
            body: bodyPayload,
          });
          if (res.status === 401) {
            try { window.sessionStorage?.removeItem(DEMO_SESSION_KEY); } catch { /* ignore */ }
            authHdrs = await ensureCarbonReadHeaders(apiBase);
            res = await fetch(`${apiBase}/api/carbon/pixel-inspect`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json', ...authHdrs },
              body: bodyPayload,
            });
          }
          if (res.ok) {
            const data = await res.json();
            if (data?.data_source === 'copernicus_cdse_live' && data?.eo_pixel_verified) return data;
          }
        } catch {
          // Fall through to same-origin Next.js Copernicus CDSE server route
        }
      }

      // 2. Same-origin Next.js server route (queries FastAPI if up, else Copernicus CDSE directly)
      try {
        const res = await fetch('/api/carbon/pixel-inspect', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
          body: bodyPayload,
        });
        if (res.ok) return await res.json();
        const body = await res.json().catch(() => null);
        return { unavailable: true, status: res.status, detail: typeof body?.detail === 'string' ? body.detail : null };
      } catch {
        return { unavailable: true, status: 0, detail: null };
      }
    };

    const fetchNominatim = async () => {
      let locationName = `Coordinates: ${latStr}, ${lngStr}`;
      let districtInfo = ecoZone.zone;
      try {
        const res = await fetch(
          `https://nominatim.openstreetmap.org/reverse?format=json&lat=${parsedLat}&lon=${parsedLng}&zoom=10&addressdetails=1`,
          { headers: { 'Accept-Language': 'en' } }
        );
        if (res.ok) {
          const data = await res.json();
          locationName = data.display_name || locationName;
          if (data.address) {
            const district = data.address.district || data.address.state_district || data.address.county || data.address.city || "";
            const state = data.address.state || "";
            const country = data.address.country || "Bangladesh";
            districtInfo = [district, state, country].filter(Boolean).join(", ");
          }
        }
      } catch {
        locationName = `${ecoZone.zone} (${latStr}, ${lngStr})`;
        districtInfo = "Bangladesh Sovereign Territory";
      }
      return { locationName, districtInfo };
    };

    const [eoData, geoData] = await Promise.all([fetchCopernicusPixel(), fetchNominatim()]);
    if (reqSeq !== pixelReqSeqRef.current) return;

    let newPixel;
    const optionalFixed = (value, digits) => (typeof value === 'number' && Number.isFinite(value) ? value.toFixed(digits) : null);
    if (eoData && !eoData.unavailable && typeof eoData.ndvi === 'number') {
      const stratumLabel = (eoData.forest_stratum || ecoZone.forestType)
        .replace(/_/g, ' ')
        .toLowerCase()
        .replace(/\b\w/g, (c) => c.toUpperCase());
      newPixel = {
        lat: latStr,
        lng: lngStr,
        name: geoData.locationName,
        region: geoData.districtInfo,
        ndvi: Number(eoData.ndvi).toFixed(3),
        evi: typeof eoData.evi === 'number' ? Number(eoData.evi).toFixed(3) : null,
        ndwi: typeof eoData.ndwi === 'number' ? Number(eoData.ndwi).toFixed(3) : null,
        biomass: optionalFixed(eoData.estimated_biomass_mg_ha, 2),
        carbon: optionalFixed(eoData.estimated_carbon_tc_ha, 2),
        confidence: eoData.confidence_label || null,
        timestamp: new Date().toLocaleTimeString(),
        forestType: stratumLabel,
        dataSource: eoData.data_source || 'copernicus_cdse_live',
        eoPixelVerified: Boolean(eoData.eo_pixel_verified),
        satelliteSources: eoData.satellite_sources || 'Copernicus CDSE Sentinel-2 L2A & Sentinel-1 GRD',
        s2SceneIds: Array.isArray(eoData.s2_scene_ids) ? eoData.s2_scene_ids : [],
        acquisitionDate: eoData.latest_acquisition_date || null,
        validPixelCount: eoData.valid_pixel_count ?? null,
        vvDb: typeof eoData.vv_db === 'number' ? Number(eoData.vv_db).toFixed(2) : null,
        vhDb: typeof eoData.vh_db === 'number' ? Number(eoData.vh_db).toFixed(2) : null,
      };
    } else {
      // No live observation: report why, and show no values. Nothing is estimated or synthesised here.
      newPixel = {
        lat: latStr,
        lng: lngStr,
        name: geoData.locationName,
        region: geoData.districtInfo,
        ndvi: null,
        evi: null,
        ndwi: null,
        biomass: null,
        carbon: null,
        confidence: null,
        timestamp: new Date().toLocaleTimeString(),
        forestType: ecoZone.forestType,
        dataSource: 'unavailable',
        eoPixelVerified: false,
        unavailableReason: describePixelUnavailable(eoData),
        satelliteSources: null,
        s2SceneIds: [],
        acquisitionDate: null,
        validPixelCount: null,
        vvDb: null,
        vhDb: null,
      };
    }

    setInspectedPixel(newPixel);

    if (storeInRegistry && newPixel.eoPixelVerified) {
      setStoredLocations(prev => {
        const exists = prev.find(p => p.lat === newPixel.lat && p.lng === newPixel.lng);
        if (exists) return prev;
        return [newPixel, ...prev].slice(0, 20);
      });
    }
  }, [selectedJob]);

  // Populate initial Sundarbans pixel live from Copernicus CDSE on mount
  const didInitialInspectRef = useRef(false);
  useEffect(() => {
    if (didInitialInspectRef.current) return;
    didInitialInspectRef.current = true;
    handlePixelClick(22.25, 89.50, { storeInRegistry: false });
  }, [handlePixelClick]);

  const handleBoundaryUpload = async (e, onComplete) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/boundary/upload`, {
        method: 'POST',
        body: formData
      });

      if (res.ok) {
        const data = await res.json();
        const polygon = data.polygon;
        const coords = polygon.coordinates[0].map(c => [c[1], c[0]]);
        if (coords[0][0] === coords[coords.length-1][0] && coords[0][1] === coords[coords.length-1][1]) {
          coords.pop();
        }
        setDrawPoints(coords);
        setIsDrawing(false);
        const lats = coords.map(c => c[0]);
        const lngs = coords.map(c => c[1]);
        setMapBounds([[Math.min(...lats), Math.min(...lngs)], [Math.max(...lats), Math.max(...lngs)]]);
        if (onComplete) onComplete();
        showToast(`Boundary '${file.name}' loaded successfully! Click 'Run AI Satellite Analysis' to calculate metrics.`, 'success');
      } else {
        showToast("Failed to parse uploaded spatial boundary. Please check GeoJSON/KML format.", "error");
      }
    } catch (err) {
      console.error(err);
      showToast("Error reading spatial boundary file.", "error");
    }
  };

  return {
    mapCenter, setMapCenter,
    mapZoom, setMapZoom,
    mapBounds, setMapBounds,
    basemap, setBasemap,
    activeLayer, setActiveLayer,
    storedLocations, setStoredLocations,
    isDrawing, setIsDrawing,
    drawPoints, setDrawPoints,
    searchQuery, setSearchQuery,
    projectName, setProjectName,
    startDate, setStartDate,
    endDate, setEndDate,
    cloudCeiling, setCloudCeiling,
    ecoZonePreset, setEcoZonePreset,
    hoverCoords, setHoverCoords,
    inspectedPixel, setInspectedPixel,
    getJobBounds,
    handleCoordsSearch,
    handlePixelClick,
    handleBoundaryUpload
  };
};
