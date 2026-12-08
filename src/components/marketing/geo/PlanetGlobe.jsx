import React from 'react';
import {
  GLOBE_VIEWBOX,
  GLOBE_LAND_PATH,
  GLOBE_BANGLADESH_PATH,
  GLOBE_GRATICULE_PATH,
  GLOBE_DHAKA_POINT,
} from './geometry';

// Orbit ellipses as paths (centre 500,500) so a CSS motion path can follow them.
const ORBIT_A = 'M -100 500 A 600 190 0 1 0 1100 500 A 600 190 0 1 0 -100 500';
const ORBIT_B = 'M -40 500 A 540 120 0 1 0 1040 500 A 540 120 0 1 0 -40 500';

/**
 * Orthographic Earth centred on Bangladesh, drawn from Natural Earth outlines (public domain).
 * Server component: ~40 KB of path data ships as HTML (gzip ~12 KB), never as JavaScript.
 * Decorative (aria-hidden); the parent <figure> provides the translated caption.
 */
export default function PlanetGlobe({ className = '' }) {
  const [px, py] = GLOBE_DHAKA_POINT;
  return (
    <svg viewBox={GLOBE_VIEWBOX} className={`cos-globe overflow-visible ${className}`} aria-hidden="true" focusable="false">
      <defs>
        <radialGradient id="cos-globe-light" cx="34%" cy="28%" r="78%">
          <stop offset="0%" className="cos-stop-day" />
          <stop offset="62%" className="cos-stop-mid" />
          <stop offset="100%" className="cos-stop-night" />
        </radialGradient>
        <radialGradient id="cos-globe-halo" cx="50%" cy="50%" r="50%">
          <stop offset="88%" className="cos-stop-halo-in" />
          <stop offset="100%" className="cos-stop-halo-out" />
        </radialGradient>
        <clipPath id="cos-globe-clip">
          <circle cx="500" cy="500" r="480" />
        </clipPath>
      </defs>

      <circle cx="500" cy="500" r="545" fill="url(#cos-globe-halo)" />
      <g className="cos-orbit-back">
        <path d={ORBIT_A} transform="rotate(-16 500 500)" className="cos-orbit cos-orbit-a" pathLength="1" />
      </g>

      <circle cx="500" cy="500" r="480" className="cos-globe-ocean" />
      <g clipPath="url(#cos-globe-clip)">
        <path d={GLOBE_GRATICULE_PATH} className="cos-globe-graticule" />
        <path d={GLOBE_LAND_PATH} className="cos-globe-land" />
        <path d={GLOBE_BANGLADESH_PATH} className="cos-globe-focus" />
        <circle cx="500" cy="500" r="480" fill="url(#cos-globe-light)" className="cos-globe-shade" />
      </g>
      <circle cx="500" cy="500" r="480" className="cos-globe-rim" />

      <g transform={`translate(${px} ${py})`} className="cos-globe-pin">
        <circle r="26" className="cos-pin-ring" />
        <circle r="7" className="cos-pin-core" />
      </g>

      <g className="cos-orbit-front">
        <path d={ORBIT_B} transform="rotate(22 500 500)" className="cos-orbit cos-orbit-b" pathLength="1" />
        <g transform="rotate(22 500 500)">
          <circle r="7" className="cos-satellite" style={{ offsetPath: `path('${ORBIT_B}')` }} />
        </g>
      </g>
    </svg>
  );
}
