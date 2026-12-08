import React from 'react';
import Script from 'next/script';
import Providers from '../components/Providers';
import '../styles/tokens.css';
import '../index.css';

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
        <link rel="preload" as="image" href="/hero_landscape.webp" type="image/webp" fetchPriority="high" />
        <Script src="/theme-init.js" strategy="beforeInteractive" />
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
