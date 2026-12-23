'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Map as MapLibreMap, NavigationControl, ScaleControl, Popup, setWorkerUrl } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { Layers, Mountain, Crosshair } from '@/components/ui/icons';
import { pointInRing } from '../features/carbon-monitoring/constants/geoUtils';
import { getCssToken, getVizPalette } from '../lib/themeColors';

// Ensure MapLibre v6 resolves its standalone module worker cleanly from Next.js public/
const maplibreWorkerUrl = '/maplibre-gl-worker.mjs';
if (typeof window !== 'undefined') {
  setWorkerUrl(maplibreWorkerUrl);
}

const EMPTY_FC = { type: 'FeatureCollection', features: [] };

// Build spatial grid cells directly from backend EO satellite pixels clipped inside the project polygon
const buildCanopyGridGeoJSON = (drawPoints, activeLayer, selectedJob) => {
  if (!drawPoints || drawPoints.length < 3) return EMPTY_FC;
  const gridCells = selectedJob?.grid_cells;
  if (!Array.isArray(gridCells) || gridCells.length === 0) return EMPTY_FC;

  const p = getVizPalette();
  const skyDeep = getCssToken('--color-viz-sky-deep');
  const emeraldMid = getCssToken('--color-viz-emerald-mid');
  const features = [];
  for (let i = 0; i < gridCells.length; i++) {
    const cell = gridCells[i];
    const cLat = Number(cell.lat);
    const cLng = Number(cell.lng);
    if (!Number.isFinite(cLat) || !Number.isFinite(cLng)) continue;
    if (!pointInRing(cLng, cLat, drawPoints)) continue;

    const cellNdvi = Number(cell.ndvi ?? 0);
    const cellEvi = Number(cell.evi ?? 0);
    const cellNdwi = Number(cell.ndwi ?? 0);
    const cellBiomass = Number(cell.biomass ?? 0);
    const cellCarbon = Number(cell.carbon ?? 0);
    const cellCarbonTotal = Number(cell.carbon_total ?? cellCarbon);
    const cellHeight = Number(cell.height ?? 0);

    let fillColor = p.accent;
    if (activeLayer === 'carbon_heatmap') {
      if (cell.stratum === 'OPEN_WATER') {
        fillColor = skyDeep;
      } else {
        const t = Math.min(1, Math.max(0, cellCarbonTotal / 250));
        fillColor = t > 0.72 ? p.violet : t > 0.48 ? p.pink : t > 0.22 ? p.amber : p.slate300;
      }
    } else if (activeLayer === 'ndwi') {
      fillColor = cellNdwi > 0.1 ? skyDeep : cellNdwi > -0.15 ? p.sky : p.skyPale;
    } else if (activeLayer === 'evi') {
      fillColor = cellEvi > 0.55 ? p.emeraldDark : cellEvi > 0.3 ? p.emerald : p.slate300;
    } else if (activeLayer === 'forest_cover') {
      fillColor = cellNdvi > 0.45 && cellBiomass > 60 ? p.emeraldForest : cellNdvi > 0.2 ? p.lime : p.slate300;
    } else {
      fillColor =
        cellNdvi < 0.12 && cellNdwi > 0.05
          ? skyDeep
          : cellNdvi > 0.72
          ? p.accent
          : cellNdvi > 0.52
          ? emeraldMid
          : cellNdvi > 0.30
          ? p.lime
          : cellNdvi > 0.15
          ? p.amber
          : p.slate300;
    }

    const halfLat = Math.max(0.0001, Number(cell.step_lat ?? 0.0005) * 0.46);
    const halfLng = Math.max(0.0001, Number(cell.step_lng ?? 0.0005) * 0.46);
    const x0 = cLng - halfLng;
    const x1 = cLng + halfLng;
    const y0 = cLat - halfLat;
    const y1 = cLat + halfLat;

    features.push({
      type: 'Feature',
      properties: {
        ndvi: Number(cellNdvi.toFixed(3)),
        evi: Number(cellEvi.toFixed(3)),
        ndwi: Number(cellNdwi.toFixed(3)),
        biomass_mg_ha: Number(cellBiomass.toFixed(1)),
        carbon_tc_ha: Number(cellCarbonTotal.toFixed(1)),
        carbon_agb_tc_ha: Number(cellCarbon.toFixed(1)),
        height_m: Number(cellHeight.toFixed(1)),
        extrude_height: Math.round(Math.max(0, cellHeight) * 45),
        color: fillColor,
        stratum: cell.stratum || null,
      },
      geometry: {
        type: 'Polygon',
        coordinates: [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]],
      },
    });
  }
  return { type: 'FeatureCollection', features };
};

const normalizeBasemap = (id) => {
  if (id === 'carto') return 'dark';
  if (id === 'satellite' || id === 'dark' || id === 'terrain' || id === 'light') return id;
  return 'satellite';
};

const createUnifiedMapStyle = (initialBasemap) => {
  const active = normalizeBasemap(initialBasemap);
  const vis = (id) => (active === id ? 'visible' : 'none');
  return {
    version: 8,
    sources: {
      'src-satellite': {
        type: 'raster',
        tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'],
        tileSize: 256,
        attribution: 'Tiles &copy; Esri &mdash; World Imagery',
        maxzoom: 18,
      },
      'src-satellite-labels': {
        type: 'raster',
        tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}'],
        tileSize: 256,
        attribution: 'Labels &copy; Esri',
        maxzoom: 18,
      },
      'src-dark': {
        type: 'raster',
        tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}'],
        tileSize: 256,
        attribution: 'Tiles &copy; Esri &mdash; Dark Gray Canvas',
        maxzoom: 16,
      },
      'src-dark-labels': {
        type: 'raster',
        tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}'],
        tileSize: 256,
        attribution: 'Labels &copy; Esri',
        maxzoom: 16,
      },
      'src-terrain': {
        type: 'raster',
        tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}'],
        tileSize: 256,
        attribution: 'Tiles &copy; Esri &mdash; World Topographic Map',
        maxzoom: 17,
      },
      'src-light': {
        type: 'raster',
        tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}'],
        tileSize: 256,
        attribution: 'Tiles &copy; Esri &mdash; Light Gray Canvas',
        maxzoom: 16,
      },
      'src-light-labels': {
        type: 'raster',
        tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}'],
        tileSize: 256,
        attribution: 'Labels &copy; Esri',
        maxzoom: 16,
      },
      'src-terrarium-dem': {
        type: 'raster-dem',
        tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],
        tileSize: 256,
        encoding: 'terrarium',
        maxzoom: 15,
      },
    },
    layers: [
      { id: 'basemap-satellite', type: 'raster', source: 'src-satellite', layout: { visibility: vis('satellite') } },
      { id: 'basemap-satellite-labels', type: 'raster', source: 'src-satellite-labels', layout: { visibility: vis('satellite') } },
      { id: 'basemap-dark', type: 'raster', source: 'src-dark', layout: { visibility: vis('dark') } },
      { id: 'basemap-dark-labels', type: 'raster', source: 'src-dark-labels', layout: { visibility: vis('dark') } },
      { id: 'basemap-terrain', type: 'raster', source: 'src-terrain', layout: { visibility: vis('terrain') } },
      { id: 'basemap-light', type: 'raster', source: 'src-light', layout: { visibility: vis('light') } },
      { id: 'basemap-light-labels', type: 'raster', source: 'src-light-labels', layout: { visibility: vis('light') } },
    ],
  };
};

const safeSetGeoJSON = (map, sourceId, data) => {
  const src = map.getSource(sourceId);
  if (src) src.setData(data || EMPTY_FC);
};

const safeSetVis = (map, layerId, visible) => {
  if (map.getLayer(layerId)) {
    map.setLayoutProperty(layerId, 'visibility', visible ? 'visible' : 'none');
  }
};

export const DmrvMapStudio = ({
  drawPoints,
  setDrawPoints,
  isDrawing,
  basemap,
  setBasemap,
  activeLayer,
  layerConfig,
  inspectedPixel,
  activeAlerts,
  selectedJob,
  mapBounds,
  mapCenter,
  mapZoom,
  onPixelClick,
  onHoverCoords,
  onFinishDrawing,
  analyzing,
  text,
}) => {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const loadedRef = useRef(false);
  const isDrawingRef = useRef(isDrawing);
  const drawPointsRef = useRef(drawPoints);
  const basemapRef = useRef(basemap);
  const mapBoundsRef = useRef(mapBounds);
  const onPixelClickRef = useRef(onPixelClick);
  const onHoverCoordsRef = useRef(onHoverCoords);
  const onFinishDrawingRef = useRef(onFinishDrawing);
  const syncLatestRef = useRef(null);

  const [is3D, setIs3D] = useState(false);
  const [showCanopyGrid, setShowCanopyGrid] = useState(true);
  const [hoverInfo, setHoverInfo] = useState({ lat: 22.15, lng: 89.5, zoom: 8.2 });

  useEffect(() => {
    isDrawingRef.current = isDrawing;
    drawPointsRef.current = drawPoints;
    basemapRef.current = basemap;
    mapBoundsRef.current = mapBounds;
    onPixelClickRef.current = onPixelClick;
    onHoverCoordsRef.current = onHoverCoords;
    onFinishDrawingRef.current = onFinishDrawing;
  }, [isDrawing, drawPoints, basemap, mapBounds, onPixelClick, onHoverCoords, onFinishDrawing]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const canvas = map.getCanvas?.();
    if (canvas) {
      canvas.style.cursor = isDrawing ? 'crosshair' : '';
    }
    if (isDrawing) {
      map.doubleClickZoom?.disable();
    } else {
      map.doubleClickZoom?.enable();
    }
  }, [isDrawing]);

  const canopyGridFC = useMemo(
    () => buildCanopyGridGeoJSON(drawPoints, activeLayer, selectedJob),
    [drawPoints, activeLayer, selectedJob]
  );

  // Initialize MapLibre WebGL instance once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = new MapLibreMap({
      container: containerRef.current,
      style: createUnifiedMapStyle(basemap || 'satellite'),
      center: [mapCenter?.[1] ?? 89.5, mapCenter?.[0] ?? 22.15],
      zoom: mapZoom ?? 8,
      pitch: 0,
      bearing: 0,
      antialias: true,
    });
    mapRef.current = map;

    map.addControl(new NavigationControl({ visualizePitch: true }), 'bottom-right');
    map.addControl(new ScaleControl({ maxWidth: 110, unit: 'metric' }), 'bottom-right');

    const resizeObserver = typeof ResizeObserver !== 'undefined'
      ? new ResizeObserver(() => {
          try {
            map.resize();
          } catch {
            // ignore resize during unmount
          }
        })
      : null;
    if (resizeObserver && containerRef.current) {
      resizeObserver.observe(containerRef.current);
    }

    map.on('load', () => {
      const p = getVizPalette();
      // GeoJSON sources
      map.addSource('aoi-polygon', { type: 'geojson', data: EMPTY_FC });
      map.addSource('aoi-draw-path', { type: 'geojson', data: EMPTY_FC });
      map.addSource('aoi-vertices', { type: 'geojson', data: EMPTY_FC });
      map.addSource('canopy-grid', { type: 'geojson', data: EMPTY_FC });
      map.addSource('alerts-points', { type: 'geojson', data: EMPTY_FC });
      map.addSource('inspected-point', { type: 'geojson', data: EMPTY_FC });

      // Canopy Grid (2D Choropleth & 3D Biomass Extrusion)
      map.addLayer({
        id: 'canopy-grid-2d',
        type: 'fill',
        source: 'canopy-grid',
        paint: {
          'fill-color': ['coalesce', ['get', 'color'], p.accent],
          'fill-opacity': 0.44,
          'fill-outline-color': 'rgba(255,255,255,0.12)',
        },
      });
      map.addLayer({
        id: 'canopy-grid-3d',
        type: 'fill-extrusion',
        source: 'canopy-grid',
        layout: { visibility: 'none' },
        paint: {
          'fill-extrusion-color': ['coalesce', ['get', 'color'], p.accent],
          'fill-extrusion-height': ['coalesce', ['get', 'extrude_height'], 600],
          'fill-extrusion-base': 0,
          'fill-extrusion-opacity': 0.85,
        },
      });

      // Project AOI Border, Live Draw Path & Vertices
      map.addLayer({
        id: 'aoi-fill',
        type: 'fill',
        source: 'aoi-polygon',
        paint: { 'fill-color': p.accent, 'fill-opacity': 0.16 },
      });
      map.addLayer({
        id: 'aoi-outline',
        type: 'line',
        source: 'aoi-polygon',
        paint: { 'line-color': p.accentBright, 'line-width': 3 },
      });
      map.addLayer({
        id: 'aoi-draw-polyline',
        type: 'line',
        source: 'aoi-draw-path',
        paint: {
          'line-color': p.amberBright,
          'line-width': 2.5,
          'line-dasharray': [2, 2],
        },
      });
      map.addLayer({
        id: 'aoi-vertex-dots',
        type: 'circle',
        source: 'aoi-vertices',
        paint: {
          'circle-radius': 6,
          'circle-color': p.amberBright,
          'circle-stroke-color': p.bgCanvas,
          'circle-stroke-width': 2,
        },
      });

      // Satellite Alerts & Inspected Pixel Pin
      map.addLayer({
        id: 'alerts-circle',
        type: 'circle',
        source: 'alerts-points',
        paint: {
          'circle-radius': 8,
          'circle-color': ['match', ['get', 'severity'], 'critical', p.red, p.amber],
          'circle-stroke-color': p.white,
          'circle-stroke-width': 2,
        },
      });
      map.addLayer({
        id: 'inspected-pixel-pin',
        type: 'circle',
        source: 'inspected-point',
        paint: {
          'circle-radius': 8,
          'circle-color': p.accentBright,
          'circle-stroke-color': p.white,
          'circle-stroke-width': 2.5,
        },
      });

      loadedRef.current = true;
      const activeBasemap = normalizeBasemap(basemapRef.current);
      ['satellite', 'dark', 'terrain', 'light'].forEach((id) => {
        const isVis = activeBasemap === id;
        safeSetVis(map, `basemap-${id}`, isVis);
        safeSetVis(map, `basemap-${id}-labels`, isVis);
      });
      if (isDrawingRef.current) {
        const canvas = map.getCanvas?.();
        if (canvas) canvas.style.cursor = 'crosshair';
        map.doubleClickZoom?.disable();
      }
      if (syncLatestRef.current) {
        syncLatestRef.current();
      }
      if (mapBoundsRef.current && mapBoundsRef.current.length === 2) {
        try {
          const [[minLat, minLng], [maxLat, maxLng]] = mapBoundsRef.current;
          if ([minLat, minLng, maxLat, maxLng].every((v) => Number.isFinite(v))) {
            map.fitBounds([[minLng, minLat], [maxLng, maxLat]], { padding: 48, maxZoom: 13, duration: 0 });
          }
        } catch {
          // Ignore malformed initial bounds
        }
      }
    });

    map.on('dblclick', (e) => {
      if (isDrawingRef.current && drawPointsRef.current?.length >= 3 && onFinishDrawingRef.current) {
        e.preventDefault();
        onFinishDrawingRef.current();
      }
    });

    map.on('mousemove', (e) => {
      setHoverInfo({
        lat: e.lngLat.lat,
        lng: e.lngLat.lng,
        zoom: map.getZoom(),
      });
      if (onHoverCoordsRef.current) {
        onHoverCoordsRef.current({ lat: e.lngLat.lat, lng: e.lngLat.lng });
      }
    });

    map.on('click', (e) => {
      if (!isDrawingRef.current) {
        const hit = map.getLayer('alerts-circle') && map.queryRenderedFeatures(e.point, { layers: ['alerts-circle'] })[0];
        // setText, not setHTML: the message comes from the server and must never be parsed as markup.
        if (hit?.properties?.message) new Popup({ offset: 12 }).setLngLat(e.lngLat).setText(hit.properties.message).addTo(map);
        if (onPixelClickRef.current) {
          onPixelClickRef.current(e.lngLat.lat, e.lngLat.lng);
        }
      } else {
        setDrawPoints((prev) => [...prev, [e.lngLat.lat, e.lngLat.lng]]);
      }
    });

    return () => {
      if (resizeObserver) resizeObserver.disconnect();
      loadedRef.current = false;
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Sync basemap raster & reference label layer visibility
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !loadedRef.current) return;
    const active = normalizeBasemap(basemap);
    ['satellite', 'dark', 'terrain', 'light'].forEach((id) => {
      const isVis = active === id;
      safeSetVis(map, `basemap-${id}`, isVis);
      safeSetVis(map, `basemap-${id}-labels`, isVis);
    });
  }, [basemap]);

  // Sync AOI polygon tint and outline with active GIS layer
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !loadedRef.current) return;
    const cfg = layerConfig?.[activeLayer];
    const p = getVizPalette();
    if (map.getLayer('aoi-fill')) {
      map.setPaintProperty('aoi-fill', 'fill-color', cfg?.fillColor || p.accent);
      map.setPaintProperty('aoi-fill', 'fill-opacity', Math.min(0.32, cfg?.fillOpacity ?? 0.22));
    }
    if (map.getLayer('aoi-outline')) {
      map.setPaintProperty('aoi-outline', 'line-color', cfg?.borderColor || p.accentBright);
    }
  }, [activeLayer, layerConfig]);

  // Sync 2D vs 3D Terrain & Biomass Extrusion mode
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !loadedRef.current) return;
    if (is3D) {
      map.setTerrain({ source: 'src-terrarium-dem', exaggeration: 1.8 });
      map.easeTo({ pitch: 52, bearing: -16, duration: 750 });
    } else {
      map.setTerrain(null);
      map.easeTo({ pitch: 0, bearing: 0, duration: 550 });
    }
    safeSetVis(map, 'canopy-grid-2d', showCanopyGrid && !is3D);
    safeSetVis(map, 'canopy-grid-3d', showCanopyGrid && is3D);
  }, [is3D, showCanopyGrid]);

  // Sync polygon, canopy grid, alerts and the inspected point
  useEffect(() => {
    const map = mapRef.current;
    const syncData = () => {
      if (!map || !map.getSource('aoi-polygon')) return;
      if (drawPoints && drawPoints.length >= 3) {
        const ring = [...drawPoints, drawPoints[0]].map((p) => [p[1], p[0]]);
        safeSetGeoJSON(map, 'aoi-polygon', {
          type: 'FeatureCollection',
          features: [{ type: 'Feature', geometry: { type: 'Polygon', coordinates: [ring] }, properties: {} }],
        });
      } else {
        safeSetGeoJSON(map, 'aoi-polygon', EMPTY_FC);
      }

      if (drawPoints && drawPoints.length >= 2 && (isDrawing || drawPoints.length < 3)) {
        safeSetGeoJSON(map, 'aoi-draw-path', {
          type: 'FeatureCollection',
          features: [{
            type: 'Feature',
            geometry: { type: 'LineString', coordinates: drawPoints.map((p) => [p[1], p[0]]) },
            properties: {},
          }],
        });
      } else {
        safeSetGeoJSON(map, 'aoi-draw-path', EMPTY_FC);
      }

      safeSetGeoJSON(map, 'aoi-vertices', {
        type: 'FeatureCollection',
        features: (isDrawing || (drawPoints && drawPoints.length < 3))
          ? (drawPoints || []).map((p, idx) => ({
              type: 'Feature',
              properties: { idx },
              geometry: { type: 'Point', coordinates: [p[1], p[0]] },
            }))
          : [],
      });

      safeSetGeoJSON(map, 'canopy-grid', canopyGridFC);
      safeSetVis(map, 'canopy-grid-2d', showCanopyGrid && !is3D);
      safeSetVis(map, 'canopy-grid-3d', showCanopyGrid && is3D);

      safeSetGeoJSON(map, 'alerts-points', {
        type: 'FeatureCollection',
        features: (activeAlerts || [])
          .filter((a) => !a.is_resolved && Array.isArray(a.location) && a.location.length === 2)
          .map((a) => ({
            type: 'Feature',
            properties: { id: a.id, severity: a.severity, alert_type: a.alert_type, message: a.message },
            geometry: { type: 'Point', coordinates: [a.location[1], a.location[0]] },
          })),
      });

      if (inspectedPixel && !isNaN(parseFloat(inspectedPixel.lat)) && !isNaN(parseFloat(inspectedPixel.lng))) {
        safeSetGeoJSON(map, 'inspected-point', {
          type: 'FeatureCollection',
          features: [{
            type: 'Feature',
            properties: {},
            geometry: { type: 'Point', coordinates: [parseFloat(inspectedPixel.lng), parseFloat(inspectedPixel.lat)] },
          }],
        });
      } else {
        safeSetGeoJSON(map, 'inspected-point', EMPTY_FC);
      }
    };

    syncLatestRef.current = syncData;
    if (!map) return;
    if (loadedRef.current) {
      syncData();
    }
  }, [drawPoints, isDrawing, canopyGridFC, activeAlerts, inspectedPixel, showCanopyGrid, is3D]);

  // Fit bounds when preset/search/job changes
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapBounds || mapBounds.length !== 2) return;
    try {
      const [[minLat, minLng], [maxLat, maxLng]] = mapBounds;
      if ([minLat, minLng, maxLat, maxLng].every((v) => Number.isFinite(v))) {
        map.fitBounds([[minLng, minLat], [maxLng, maxLat]], { padding: 48, maxZoom: 13, duration: 600 });
      }
    } catch {
      // Ignore malformed transient bounds
    }
  }, [mapBounds]);

  const handleFitAoi = () => {
    const map = mapRef.current;
    if (!map || !drawPoints || drawPoints.length < 3) return;
    const lats = drawPoints.map((p) => p[0]);
    const lngs = drawPoints.map((p) => p[1]);
    map.fitBounds(
      [[Math.min(...lngs), Math.min(...lats)], [Math.max(...lngs), Math.max(...lats)]],
      { padding: 54, maxZoom: 13, pitch: is3D ? 52 : 0, duration: 600 }
    );
  };

  return (
    <div className="relative rounded-surface overflow-hidden border border-border-subtle h-[560px] z-10 select-none bg-bg-surface">
      <div ref={containerRef} role="application" aria-label={text.map} className="w-full h-full" />

      {/* WebGL Studio Controls Bar (Top Left) */}
      <div className="absolute top-3 left-3 z-20 flex flex-wrap items-center gap-1.5 max-w-[calc(100%-13.5rem)] sm:max-w-[65%]">
        <button
          type="button"
          aria-pressed={is3D}
          onClick={() => setIs3D((v) => !v)}
          className={`px-2.5 sm:px-3 py-1.5 rounded-surface text-caption font-bold flex items-center gap-1.5 border backdrop-blur-md transition-all cursor-pointer ${
            is3D
              ? 'bg-accent text-fg-inverse border-accent shadow-md'
              : 'bg-bg-surface/90 text-fg-primary border-border-subtle hover:border-accent/50'
          }`}
        >
          <Mountain size={13} />
          <span>{is3D ? text.view3d : text.view2d}</span>
        </button>

        <button
          type="button"
          aria-pressed={showCanopyGrid}
          onClick={() => setShowCanopyGrid((v) => !v)}
          className={`px-2.5 sm:px-3 py-1.5 rounded-surface text-caption font-bold flex items-center gap-1.5 border backdrop-blur-md transition-all cursor-pointer ${
            showCanopyGrid
              ? 'bg-bg-surface/90 text-accent border-accent/40'
              : 'bg-bg-surface/90 text-fg-muted border-border-subtle'
          }`}
        >
          <Layers size={13} />
          <span>{text.grid}</span>
        </button>

        <button
          type="button"
          onClick={handleFitAoi}
                    className="px-2.5 py-1.5 rounded-surface text-caption font-bold flex items-center gap-1 bg-bg-surface/90 text-fg-secondary hover:text-fg-primary border border-border-subtle backdrop-blur-md transition-all cursor-pointer"
        >
          <Crosshair size={13} />
          <span>{text.fit}</span>
        </button>
      </div>

      {/* Basemap Quick Switcher Pills (Bottom Center-Left) */}
      <div className="hidden sm:flex items-center gap-1 absolute bottom-12 left-3 z-20 bg-bg-surface/90 backdrop-blur-md border border-border-subtle rounded-surface p-1">
        {[
          { id: 'satellite', label: text.basemaps.satellite },
          { id: 'dark', label: text.basemaps.dark },
          { id: 'terrain', label: text.basemaps.terrain },
          { id: 'light', label: text.basemaps.light },
        ].map((b) => (
          <button
            key={b.id}
            type="button"
            aria-pressed={normalizeBasemap(basemap) === b.id}
            onClick={() => setBasemap && setBasemap(b.id)}
            className={`px-2 py-1 rounded-control text-caption font-bold transition-colors cursor-pointer ${
              normalizeBasemap(basemap) === b.id ? 'bg-accent text-fg-inverse' : 'text-fg-muted hover:text-fg-primary'
            }`}
          >
            {b.label}
          </button>
        ))}
      </div>

      {/* Lat/Lng/Zoom HUD (Bottom Left) */}
      <div className="absolute bottom-3 left-3 bg-bg-surface/90 backdrop-blur-md border border-border-subtle px-3 py-1.5 rounded-control text-caption text-fg-secondary font-mono z-20">
        Lat: {hoverInfo.lat.toFixed(5)}, Lng: {hoverInfo.lng.toFixed(5)} · Z{hoverInfo.zoom.toFixed(1)}
        {isDrawing && <span className="ml-2 text-status-warning font-bold">{text.drawing}</span>}
      </div>

      {/* Map Loading overlay */}
      {analyzing && (
        <div className="absolute inset-0 bg-bg-canvas/85 backdrop-blur-sm z-30 flex flex-col items-center justify-center space-y-4">
          <div className="w-12 h-12 border-4 border-accent border-t-transparent rounded-full animate-spin"></div>
          <p role="status" className="text-lg font-bold text-fg-primary">{text.running}</p>
        </div>
      )}

      {/* Dynamic Legend Overlay (Top Right) */}
      <div className="absolute top-2.5 right-2.5 sm:top-4 sm:right-4 bg-bg-surface/95 backdrop-blur-md border border-border-subtle p-2.5 sm:p-3.5 rounded-surface w-[158px] sm:w-[220px] z-20 space-y-2 shadow-xl">
        <div className="flex items-center justify-between gap-2">
          <h4 className="text-caption font-semibold text-fg-secondary">
            {text.legend}
          </h4>
        </div>

        <div className="flex items-center space-x-3">
          <div
            className="w-3 h-20 rounded shadow-inner shrink-0"
            style={{ background: layerConfig?.[activeLayer]?.gradientCSS || 'linear-gradient(to top, var(--color-viz-earth), var(--color-viz-amber), var(--color-viz-lime), var(--color-accent-default))' }}
          />
          <div className="flex flex-col justify-between h-20 text-caption text-fg-secondary font-mono">
            {(layerConfig?.[activeLayer]?.ticks || ['High (0.85)', 'Med (0.50)', 'Low (0.15)']).map((tick, i) => (
              <span key={i} className={i === 0 ? 'text-fg-primary font-semibold' : ''}>{tick}</span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default DmrvMapStudio;
