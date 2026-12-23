/** @type {import('tailwindcss').Config} */
// Every colour, size and radius reads a token of src/styles/tokens.css; themes change the token, never the class.
const rgb = (token) => `rgb(var(--color-${token}-rgb) / <alpha-value>)`;
const mix = (token) => `color-mix(in srgb, var(--color-${token}) calc(<alpha-value> * 100%), transparent)`;

export default {
  darkMode: 'class',
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      screens: { '3xl': '1800px' }, // room for a permanent evidence panel beside the content
      colors: {
        bg: { canvas: rgb('bg-canvas'), surface: rgb('bg-surface'), muted: rgb('bg-muted'), elevated: rgb('bg-elevated') },
        fg: { DEFAULT: rgb('fg-primary'), primary: rgb('fg-primary'), secondary: rgb('fg-secondary'), muted: rgb('fg-muted'), accent: rgb('fg-accent'), inverse: rgb('fg-inverse') },
        border: { DEFAULT: rgb('border-subtle'), subtle: rgb('border-subtle'), strong: rgb('border-strong') },
        accent: { DEFAULT: rgb('accent-default'), hover: rgb('accent-hover'), active: rgb('accent-active'), muted: 'rgb(var(--color-accent-default-rgb) / 0.12)' },
        status: { success: mix('status-success'), warning: mix('status-warning'), danger: mix('status-error'), info: mix('status-info') },
        scope: { 1: mix('scope-1'), 2: mix('scope-2'), 3: mix('scope-3') },
        'secondary-accent': rgb('secondary-accent'),
      },
      // Bangla text sets lang="bn" (or .script-bengali) which selects var(--font-bengali-stack) in tokens.css;
      // keeping the Latin stacks free of var(--font-bengali) avoids loading the 106 KB Bengali font on English pages.
      fontFamily: {
        sans: ['var(--font-inter)', 'system-ui', '-apple-system', 'sans-serif'],
        display: ['var(--font-display-face)', 'var(--font-inter)', 'system-ui', 'sans-serif'],
        mono: ['var(--font-mono-face)', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      // The type scale: one name per role (02_DESIGN_SYSTEM_AND_BRAND.md).
      fontSize: {
        display: ['var(--type-display)', { lineHeight: '1.04', letterSpacing: '-0.03em' }],
        h1: ['var(--type-h1)', { lineHeight: '1.12', letterSpacing: '-0.02em' }],
        h2: ['var(--type-h2)', { lineHeight: '1.2', letterSpacing: '-0.015em' }],
        h3: ['var(--type-h3)', { lineHeight: '1.3' }],
        body: ['var(--type-body)', { lineHeight: '1.6' }],
        ui: ['0.875rem', { lineHeight: '1.45' }],
        caption: ['0.75rem', { lineHeight: '1.45' }],
        metric: ['clamp(2.25rem, 4vw, 3.5rem)', { lineHeight: '1.05', letterSpacing: '-0.03em' }],
      },
      borderRadius: { control: 'var(--radius-sm)', surface: 'var(--radius-md)', pill: 'var(--radius-pill)' },
      boxShadow: { card: 'var(--shadow-card)', elevated: 'var(--shadow-elevated)' },
      spacing: { rail: 'var(--sidebar-expanded)', 'rail-slim': 'var(--sidebar-collapsed)' },
      transitionDuration: { micro: '120ms', fast: '180ms', standard: '240ms', deliberate: '360ms' },
      minHeight: { screen: ['100vh', '100dvh'] },
      height: { screen: ['100vh', '100dvh'] },
    },
  },
  plugins: [],
};
