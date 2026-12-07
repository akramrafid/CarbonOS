import React from 'react';
import Providers from '../components/Providers';
import '../styles/tokens.css';
import '../index.css';

const THEME_INIT_SCRIPT = `(function() {
  try {
    var saved = localStorage.getItem('carbonos-theme') || localStorage.getItem('theme');
    var mode = (saved === 'light' || saved === 'dark' || saved === 'system') ? saved : 'system';
    var sysDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    var resolved = mode === 'system' ? (sysDark ? 'dark' : 'light') : mode;
    var root = document.documentElement;
    root.setAttribute('data-theme', resolved);
    root.setAttribute('data-theme-mode', mode);
    root.style.colorScheme = resolved;
    if (resolved === 'dark') {
      root.classList.add('dark');
      root.classList.remove('light');
    } else {
      root.classList.remove('dark');
      root.classList.add('light');
    }
  } catch (e) {
    var fallbackDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    var fallback = fallbackDark ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', fallback);
    document.documentElement.setAttribute('data-theme-mode', 'system');
    document.documentElement.style.colorScheme = fallback;
    document.documentElement.classList.toggle('dark', fallback === 'dark');
    document.documentElement.classList.toggle('light', fallback !== 'dark');
  }
})();`;

export const metadata = {
  title: 'CarbonZero | Digital MRV & Carbon Accounting Workspace',
  description:
    "Independent digital MRV, corporate GHG accounting, and forestry monitoring software engineered for Bangladesh's climate and Article 6 workflows.",
  keywords:
    'Carbon Credit, Bangladesh, CarbonZero, Article 6, MRV, Climate Finance, Carbon Registry, ESG, Sustainability',
  authors: [{ name: 'CarbonZero' }],
  robots: 'index, follow',
  icons: {
    icon: '/logo-mark-light.png',
  },
  openGraph: {
    type: 'website',
    url: 'https://carbonzerobd.com/',
    title: 'CarbonZero | Digital MRV & Carbon Accounting Workspace',
    description:
      "Independent digital MRV, corporate GHG accounting, and forestry monitoring software engineered for Bangladesh's climate workflows.",
  },
  twitter: {
    card: 'summary_large_image',
    title: 'CarbonZero | Digital MRV & Carbon Accounting Workspace',
    description:
      "Independent digital MRV, corporate GHG accounting, and forestry monitoring software engineered for Bangladesh's climate workflows.",
  },
};

export const viewport = {
  width: 'device-width',
  initialScale: 1,
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <meta name="referrer" content="strict-origin-when-cross-origin" />
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
        <link rel="preconnect" href="https://fonts.googleapis.com" crossOrigin="anonymous" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link rel="dns-prefetch" href="https://fonts.googleapis.com" />
        <link
          href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&family=Montserrat:wght@600;700;800&family=Noto+Sans:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
