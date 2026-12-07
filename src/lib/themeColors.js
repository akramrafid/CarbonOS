/**
 * Resolves semantic CSS design tokens from :root / [data-theme] at runtime
 * for APIs that require concrete color strings (HTML5 2D Canvas, MapLibre WebGL, Leaflet).
 */
export function getCssToken(tokenName, fallbackToken) {
  if (typeof window === 'undefined' || !document?.documentElement) {
    return fallbackToken ? `var(${fallbackToken})` : `var(${tokenName})`;
  }
  const styles = window.getComputedStyle(document.documentElement);
  const val = styles.getPropertyValue(tokenName)?.trim();
  if (val) return val;
  if (fallbackToken) {
    const fb = styles.getPropertyValue(fallbackToken)?.trim();
    if (fb) return fb;
  }
  return '';
}

export function getVizPalette() {
  return {
    accent: getCssToken('--color-accent-default'),
    accentBright: getCssToken('--color-viz-emerald-bright'),
    emerald: getCssToken('--color-viz-emerald'),
    emeraldDark: getCssToken('--color-viz-emerald-deep'),
    emeraldForest: getCssToken('--color-viz-emerald-forest'),
    lime: getCssToken('--color-viz-lime'),
    cyan: getCssToken('--color-viz-cyan'),
    sky: getCssToken('--color-viz-sky'),
    skyPale: getCssToken('--color-viz-sky-pale'),
    teal: getCssToken('--color-viz-teal'),
    amber: getCssToken('--color-viz-amber'),
    amberBright: getCssToken('--color-viz-amber-bright'),
    amberSoft: getCssToken('--color-viz-amber-soft'),
    orange: getCssToken('--color-viz-orange'),
    rose: getCssToken('--color-viz-rose'),
    red: getCssToken('--color-viz-red'),
    pink: getCssToken('--color-viz-pink'),
    purple: getCssToken('--color-viz-purple'),
    violet: getCssToken('--color-viz-violet'),
    slate300: getCssToken('--color-viz-slate-300'),
    slate500: getCssToken('--color-viz-slate-500'),
    fgPrimary: getCssToken('--color-fg-primary'),
    fgInverse: getCssToken('--color-fg-inverse'),
    bgCanvas: getCssToken('--color-bg-canvas'),
    white: getCssToken('--color-viz-white'),
  };
}
