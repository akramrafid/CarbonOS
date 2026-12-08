import React from 'react';
import { ATLAS_BANGLADESH_PATH, ATLAS_NEIGHBOUR_PATH, ATLAS_RIVER_PATHS } from './geometry';
import { ATLAS_VIEWBOX, ATLAS_BOX, ATLAS_SIZE } from './atlasPoints';

// Same equirectangular scaling as scripts/build_marketing_geography.py (120 units per degree, cos 23.7° for longitude).
const SCALE = 120;
const LON_SCALE = SCALE * Math.cos((23.7 * Math.PI) / 180);
const [LON_MIN, LAT_MIN, LON_MAX, LAT_MAX] = ATLAS_BOX;
const [WIDTH, HEIGHT] = ATLAS_SIZE;

const MERIDIANS = [88, 89, 90, 91, 92];
const PARALLELS = [21, 22, 23, 24, 25, 26];

/**
 * Static Bangladesh reference map (Natural Earth, public domain): boundary, neighbours, river centrelines and a
 * 1° graticule. Server component; the client AtlasPreview overlays translated labels and focus controls and
 * toggles layers through data attributes on its wrapper.
 */
export default function AtlasMap() {
  return (
    <svg viewBox={ATLAS_VIEWBOX} className="cos-atlas block h-full w-full" aria-hidden="true" focusable="false">
      <rect x="0" y="0" width={WIDTH} height={HEIGHT} className="cos-atlas-sea" />
      <g className="cos-atlas-graticule">
        {MERIDIANS.filter((lon) => lon > LON_MIN && lon < LON_MAX).map((lon) => {
          const x = (lon - LON_MIN) * LON_SCALE;
          return (
            <g key={`m${lon}`}>
              <line x1={x} x2={x} y1="0" y2={HEIGHT} />
              <text x={x + 4} y={HEIGHT - 8}>{`${lon}°E`}</text>
            </g>
          );
        })}
        {PARALLELS.filter((lat) => lat > LAT_MIN && lat < LAT_MAX).map((lat) => {
          const y = (LAT_MAX - lat) * SCALE;
          return (
            <g key={`p${lat}`}>
              <line x1="0" x2={WIDTH} y1={y} y2={y} />
              <text x="6" y={y - 4}>{`${lat}°N`}</text>
            </g>
          );
        })}
      </g>
      <path d={ATLAS_NEIGHBOUR_PATH} className="cos-atlas-neighbour" />
      <path d={ATLAS_BANGLADESH_PATH} className="cos-atlas-country" />
      <g data-layer="rivers" className="cos-atlas-layer">
        {Object.entries(ATLAS_RIVER_PATHS).map(([name, d]) => (
          <path key={name} d={d} data-river={name} className="cos-atlas-river" />
        ))}
      </g>
    </svg>
  );
}
