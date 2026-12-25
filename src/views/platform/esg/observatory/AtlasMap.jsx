'use client';

// The map with one or two stored images on it, or the same images without a map: for a device that cannot draw one, and for
// anybody who wants to save memory and data.
import { useEffect, useMemo, useRef, useState } from 'react';
import dynamic from 'next/dynamic';
import { Button } from '../ui';
import { getVizPalette } from '../../../../lib/themeColors';
import { boundsOf } from './observatoryModel';
import { useObservatoryTexts } from './texts';

const SIZE = 'h-[max(20rem,52dvh)] lg:h-[max(30rem,calc(100dvh-21rem))]';
const MapCanvas = dynamic(() => import('../../../../components/ui/MapCanvas').then((m) => m.MapCanvas), { ssr: false, loading: () => <div className={`bg-bg-muted ${SIZE}`} /> });

const shapes = (features) => ({ type: 'FeatureCollection', features });
const feature = (geometry, properties = {}) => ({ type: 'Feature', properties, geometry });
export const pointAt = (position) => feature({ type: 'Point', coordinates: position });

function mapLayers() {
  const p = getVizPalette();
  return [
    { id: 'site-edge', type: 'line', source: 'site', paint: { 'line-color': p.emeraldForest, 'line-width': 6 } },
    { id: 'site', type: 'line', source: 'site', paint: { 'line-color': p.white, 'line-width': 2.5 } },
    { id: 'drawing', type: 'line', source: 'drawing', filter: ['==', ['geometry-type'], 'LineString'], paint: { 'line-color': p.amberBright, 'line-width': 2.5, 'line-dasharray': [2, 2] } },
    { id: 'corners', type: 'circle', source: 'drawing', filter: ['==', ['geometry-type'], 'Point'], paint: { 'circle-radius': 6, 'circle-color': p.amberBright, 'circle-stroke-color': p.bgCanvas, 'circle-stroke-width': 2 } },
    { id: 'field', type: 'circle', source: 'field', paint: { 'circle-radius': 7, 'circle-color': p.accentBright, 'circle-stroke-color': p.white, 'circle-stroke-width': 2.5 } },
    { id: 'place', type: 'circle', source: 'place', paint: { 'circle-radius': 8, 'circle-color': 'transparent', 'circle-stroke-color': p.amberBright, 'circle-stroke-width': 3 } },
  ];
}

/**
 * images: [{ id, canvas, corners, stamp, opacity }], `alt` says in words what they show. The background comes from an outside company, which
 * learns roughly where somebody looks: `outside` loads it at once, otherwise a person asks for it, and without `canAsk` it is never loaded.
 */
export function AtlasMap({ geometry, images = [], field = [], place = null, drawing = null, alt = '', name, onPick, mapRef, bounds, shown, light, setLight, outside = false, canAsk = true, readable = true }) {
  const { G } = useObservatoryTexts();
  const [plain, setPlain] = useState(!outside);
  const [pictures, setPictures] = useState('shown');
  const [state, setState] = useState('loading');
  const layers = useMemo(() => mapLayers(), []);
  const box = useMemo(() => bounds || (geometry ? boundsOf(geometry) : [[20.7, 88], [26.6, 92.7]]), [bounds, geometry]);
  const data = useMemo(() => ({
    site: shapes(geometry ? [feature(geometry)] : []), field: shapes(field.map(pointAt)), place: shapes(place ? [pointAt(place)] : []),
    drawing: shapes(drawing?.length ? [...(drawing.length > 1 ? [feature({ type: 'LineString', coordinates: drawing.map(([lat, lon]) => [lon, lat]) })] : []), ...drawing.map(([lat, lon]) => pointAt([lon, lat]))] : []),
  }), [geometry, field, place, drawing]);
  const flat = light || state === 'unsupported';
  return (
    <div className="space-y-2" data-atlas-map={flat ? 'light' : 'map'} data-layer-shown={shown || undefined}>
      {flat ? images.length > 0 && <Flat images={images} alt={alt} /> : (
        <div className="relative">
          <MapCanvas className={`rounded-surface ${SIZE}`} mapRef={mapRef} label={G('map', { site: name })} unsupported={G('unsupported')} background={plain ? 'none' : 'satellite'}
            data={data} layers={layers} images={images} bounds={box} crosshair={Boolean(onPick)} onPictures={setPictures} onState={setState} onPick={onPick} />
          {state === 'loading' && images.length > 0 && <div className="absolute inset-0"><Flat images={images} alt={alt} /></div>}{/* the image does not wait for the map program */}
        </div>)}
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <p className="max-w-prose text-caption text-fg-secondary">{state === 'unsupported' ? G('unsupported') : flat ? G('lightNote') : `${G(plain ? 'backgroundOff' : pictures === 'missing' ? 'backgroundMissing' : 'background')} ${G('mapHint')}${readable ? ` ${G('mapRead')}` : ''}`}</p>
        <div className="flex flex-wrap gap-1">
          {!flat && canAsk && <Button size="sm" variant="ghost" aria-pressed={plain} onClick={() => setPlain(!plain)}>{G(plain ? 'backgroundPlain' : 'backgroundPicture')}</Button>}
          {setLight && state !== 'unsupported' && <Button size="sm" variant="ghost" data-light-toggle onClick={() => setLight(!light)}>{G(light ? 'withMap' : 'light')}</Button>}
        </div>
      </div>
    </div>);
}

function Flat({ images, alt }) {
  return (
    <div role="img" aria-label={alt} className={`relative w-full overflow-hidden rounded-surface bg-bg-muted ${SIZE}`}>
      {images.map((i) => <Copy key={i.id} image={i} />)}
    </div>);
}
function Copy({ image: { canvas, stamp, opacity = 1 } }) {
  const own = useRef(null);
  useEffect(() => {
    Object.assign(own.current, { width: canvas.width, height: canvas.height });
    own.current.getContext('2d').drawImage(canvas, 0, 0);
  }, [canvas, stamp]);
  return <canvas ref={own} className="absolute inset-0 h-full w-full object-contain" style={{ opacity, imageRendering: 'pixelated' }} />;
}
