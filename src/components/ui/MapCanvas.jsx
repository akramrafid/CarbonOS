'use client';

// The one map of the product. MapLibre draws; this component keeps the drawing in step with its props. Pictures of the
// background come from an outside service and may be missing: the shapes in `data` are drawn all the same.
// Without a mouse: arrow keys move the map, + and - zoom, and the page acts on the middle of the map (`mapRef`).
import { useEffect, useRef, useState } from 'react';
import { Map as MapLibre, NavigationControl, ScaleControl, setWorkerUrl } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { getCssToken } from '../../lib/themeColors';

if (typeof window !== 'undefined') setWorkerUrl('/maplibre-gl-worker.mjs');

const picture = (service, attribution, maxzoom = 16) => ({
  type: 'raster', tileSize: 256, maxzoom, attribution, tiles: [`https://server.arcgisonline.com/ArcGIS/rest/services/${service}/MapServer/tile/{z}/{y}/{x}`],
});
const BACKGROUNDS = {
  satellite: [picture('World_Imagery', 'Esri World Imagery', 18), picture('Reference/World_Boundaries_and_Places', 'Labels: Esri', 18)],
  terrain: [picture('World_Topo_Map', 'Esri World Topographic Map', 17)],
  dark: [picture('Canvas/World_Dark_Gray_Base', 'Esri Dark Gray Canvas'), picture('Canvas/World_Dark_Gray_Reference', 'Labels: Esri')],
  light: [picture('Canvas/World_Light_Gray_Base', 'Esri Light Gray Canvas'), picture('Canvas/World_Light_Gray_Reference', 'Labels: Esri')],
};
const EMPTY = { type: 'FeatureCollection', features: [] };
const NO_IMAGES = [];
const isPicture = (id) => id?.startsWith('picture-');
const fit = (map, bounds, options) => map.fitBounds(bounds.map(([lat, lng]) => [lng, lat]), { padding: 48, maxZoom: 13, ...options });

/**
 * `data` is GeoJSON by name, `layers` MapLibre layers over those names; `bounds` is [[south, west], [north, east]].
 * `images` are canvases laid between background and shapes: [{ id, canvas, corners, stamp, opacity }], corners from the upper left
 * clockwise in [lng, lat]. A new `stamp` says that the canvas was painted again. Pixels keep their edges when enlarged.
 * `onPictures` says whether the background arrived: 'shown' or 'missing'. `unsupported` stands in without WebGL.
 */
export function MapCanvas({ label, background, data, layers, images = NO_IMAGES, bounds, crosshair = false, onPick, onDoublePick, onPictures, onState, mapRef, unsupported, className = '', children }) {
  const box = useRef(null);
  const own = useRef(null);
  const latest = useRef({});
  const painted = useRef({}); // images on the map, by layer
  const [state, setState] = useState('loading'); // 'loading' | 'ready' | 'unsupported'
  useEffect(() => { onState?.(state); }, [state, onState]);
  latest.current = { bounds, onPick, onDoublePick, onPictures };

  useEffect(() => {
    let map;
    try {
      map = new MapLibre({
        container: box.current, bounds: [[88, 20.7], [92.7, 26.6]], attributionControl: { compact: true },
        style: { version: 8, sources: {}, layers: [{ id: 'ground', type: 'background', paint: { 'background-color': getCssToken('--color-bg-muted') } }] },
      });
    } catch {
      setState('unsupported');
      return undefined;
    }
    own.current = map;
    if (mapRef) mapRef.current = map;
    map.touchZoomRotate.disableRotation();
    map.addControl(new NavigationControl({ showCompass: false }), 'top-right');
    map.addControl(new ScaleControl({ maxWidth: 110, unit: 'metric' }), 'bottom-left');
    const resize = new ResizeObserver(() => map.resize());
    resize.observe(box.current);
    map.on('load', () => { setState('ready'); if (latest.current.bounds) fit(map, latest.current.bounds, { duration: 0 }); });
    map.on('click', (e) => latest.current.onPick?.(e.lngLat.lat, e.lngLat.lng, e));
    map.on('dblclick', (e) => { if (latest.current.onDoublePick?.()) e.preventDefault(); });
    map.on('sourcedata', (e) => { if (e.tile && isPicture(e.sourceId)) latest.current.onPictures?.('shown'); });
    map.on('error', (e) => { if (isPicture(e.sourceId)) latest.current.onPictures?.('missing'); });
    return () => { resize.disconnect(); map.remove(); own.current = null; painted.current = {}; if (mapRef) mapRef.current = null; };
  }, [mapRef]);

  // The background, always below the shapes.
  useEffect(() => {
    const map = own.current;
    if (state !== 'ready') return;
    map.setPaintProperty('ground', 'background-color', getCssToken('--color-bg-muted'));
    const first = map.getStyle().layers.find((l) => l.id !== 'ground' && !isPicture(l.id))?.id; // an image or a shape
    [0, 1].forEach((i) => {
      const id = `picture-${i}`;
      if (map.getLayer(id)) { map.removeLayer(id); map.removeSource(id); }
      const source = BACKGROUNDS[background][i];
      if (source) { map.addSource(id, source); map.addLayer({ id, type: 'raster', source: id }, first); }
    });
  }, [state, background]);

  useEffect(() => {
    const map = own.current;
    if (state !== 'ready') return;
    Object.entries(data).forEach(([id, shapes]) => {
      if (map.getSource(id)) map.getSource(id).setData(shapes || EMPTY);
      else map.addSource(id, { type: 'geojson', data: shapes || EMPTY });
    });
    layers.forEach((layer) => { if (!map.getLayer(layer.id)) map.addLayer(layer); });
  }, [state, data, layers]);

  useEffect(() => {
    const map = own.current;
    if (state !== 'ready') return;
    const wanted = Object.fromEntries(images.map((i) => [`image-${i.id}`, i]));
    Object.keys(painted.current).filter((id) => painted.current[id].canvas !== wanted[id]?.canvas).forEach((id) => { map.removeLayer(id); map.removeSource(id); delete painted.current[id]; });
    const above = map.getStyle().layers.find((l) => l.id !== 'ground' && !isPicture(l.id) && !l.id.startsWith('image-'))?.id;
    Object.entries(wanted).forEach(([id, image]) => {
      const before = painted.current[id];
      if (!before) {
        map.addSource(id, { type: 'canvas', canvas: image.canvas, coordinates: image.corners, animate: false });
        map.addLayer({ id, type: 'raster', source: id, paint: { 'raster-resampling': 'nearest', 'raster-fade-duration': 0, 'raster-opacity': image.opacity ?? 1 } }, above);
      } else {
        if (before.corners !== image.corners) map.getSource(id).setCoordinates(image.corners);
        if (before.opacity !== image.opacity) map.setPaintProperty(id, 'raster-opacity', image.opacity ?? 1);
        if (before.stamp !== image.stamp) { map.getSource(id).play(); map.once('render', () => map.getSource(id)?.pause()); }
      }
      painted.current[id] = image;
    });
  }, [state, images]);

  useEffect(() => { if (state === 'ready' && bounds) fit(own.current, bounds); }, [state, bounds]);
  useEffect(() => { if (state === 'ready') own.current.getCanvas().style.cursor = crosshair ? 'crosshair' : ''; }, [state, crosshair]);

  return (
    <div className={`relative isolate overflow-hidden bg-bg-muted ${className}`} data-map-state={state}>
      {state === 'unsupported' ? <p role="alert" className="p-6 text-base text-fg-primary">{unsupported}</p> : <div ref={box} role="application" aria-label={label} className="h-full w-full" />}
      {children}
    </div>
  );
}
