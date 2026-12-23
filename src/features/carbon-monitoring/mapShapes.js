// What the atlas draws, as GeoJSON. Points are [lat, lng] in the page and [lng, lat] here.
import { getVizPalette } from '../../lib/themeColors.js';
import { pointInRing } from './constants/geoUtils.js';
import { LAYER_CONFIG } from './constants/layerConfig.js';

const collection = (features) => ({ type: 'FeatureCollection', features });
const feature = (type, coordinates, properties = {}) => ({ type: 'Feature', properties, geometry: { type, coordinates } });
const at = ([lat, lng]) => [lng, lat];
const number = (value) => (value === null || value === undefined || value === '' || !Number.isFinite(Number(value)) ? null : Number(value));

export const placeShape = (points) => collection(points.length >= 3 ? [feature('Polygon', [[...points, points[0]].map(at)])] : []);
export const drawingShape = (points, drawing) => collection(!drawing ? [] : [
  ...(points.length > 1 ? [feature('LineString', points.map(at))] : []), ...points.map((p) => feature('Point', at(p))),
]);
export const pointShape = (point) => collection(point ? [feature('Point', [Number(point.lng), Number(point.lat)])] : []);
export const alertShapes = (alerts) => collection(alerts.filter((a) => !a.is_resolved && a.location?.length === 2).map((a) => feature('Point', at(a.location), { id: a.id })));

/** The colour of one cell, or null when the server gave no value: such a cell stays empty and is counted. */
export function cellColor(cell, layer) {
  const value = number(cell[layer.field] ?? (layer.field === 'carbon_total' ? cell.carbon : null));
  return value === null ? null : layer.steps.findLast((step) => step.from === null || value >= step.from).color;
}

/** The result of a job as cells inside the place, and how many of them have no value for this layer. */
export function resultCells(points, layerId, job) {
  const inside = points.length < 3 ? [] : (job?.grid_cells ?? []).filter((c) => number(c.lat) !== null && number(c.lng) !== null && pointInRing(Number(c.lng), Number(c.lat), points));
  let missing = 0;
  const features = inside.flatMap((cell) => {
    const color = cellColor(cell, LAYER_CONFIG[layerId]);
    if (!color) { missing += 1; return []; }
    const [y, x, dy, dx] = [Number(cell.lat), Number(cell.lng), (number(cell.step_lat) ?? 0.0005) * 0.46, (number(cell.step_lng) ?? 0.0005) * 0.46];
    return [feature('Polygon', [[[x - dx, y - dy], [x + dx, y - dy], [x + dx, y + dy], [x - dx, y + dy], [x - dx, y - dy]]], { color })];
  });
  return { shapes: collection(features), missing, total: inside.length };
}

// The Natural Earth lines are drawn for a map of the whole country. Close up they are only a hint, so they fade.
const countryScale = (full) => ['interpolate', ['linear'], ['zoom'], 7, full, 8.5, full * 0.25];

/** Every line has a dark edge below it, so that it can be seen on a picture as well as on a plain background. */
export function atlasLayers() {
  const p = getVizPalette();
  const only = (type) => ['==', ['geometry-type'], type];
  return [
    { id: 'river', type: 'line', source: 'reference', filter: ['==', ['get', 'kind'], 'river'], paint: { 'line-color': p.sky, 'line-width': 1, 'line-opacity': countryScale(0.7) } },
    { id: 'boundary-edge', type: 'line', source: 'reference', filter: ['==', ['get', 'kind'], 'boundary'], paint: { 'line-color': p.bgCanvas, 'line-width': 3.5, 'line-opacity': countryScale(0.6) } },
    { id: 'boundary', type: 'line', source: 'reference', filter: ['==', ['get', 'kind'], 'boundary'], paint: { 'line-color': p.accentBright, 'line-width': 1.25, 'line-opacity': countryScale(1) } },
    { id: 'cells', type: 'fill', source: 'cells', paint: { 'fill-color': ['get', 'color'], 'fill-opacity': 0.78 } },
    { id: 'place-edge', type: 'line', source: 'place', paint: { 'line-color': p.bgCanvas, 'line-width': 5 } },
    { id: 'place', type: 'line', source: 'place', paint: { 'line-color': p.white, 'line-width': 2.5 } },
    { id: 'drawing', type: 'line', source: 'drawing', filter: only('LineString'), paint: { 'line-color': p.amberBright, 'line-width': 2.5, 'line-dasharray': [2, 2] } },
    { id: 'corners', type: 'circle', source: 'drawing', filter: only('Point'), paint: { 'circle-radius': 6, 'circle-color': p.amberBright, 'circle-stroke-color': p.bgCanvas, 'circle-stroke-width': 2 } },
    { id: 'alerts', type: 'circle', source: 'alerts', paint: { 'circle-radius': 8, 'circle-color': p.amber, 'circle-stroke-color': p.white, 'circle-stroke-width': 2 } },
    { id: 'point', type: 'circle', source: 'point', paint: { 'circle-radius': 7, 'circle-color': p.accentBright, 'circle-stroke-color': p.bgCanvas, 'circle-stroke-width': 2.5 } },
  ];
}
