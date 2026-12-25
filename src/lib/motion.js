// Motion lives in CSS (the --motion-* tokens of src/styles/tokens.css and the keyframes of src/index.css), where one
// media query turns it off. This is for the few movements a script starts, such as scrolling.
export const getPrefersReducedMotion = () => typeof window !== 'undefined'
  && typeof window.matchMedia === 'function'
  && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
