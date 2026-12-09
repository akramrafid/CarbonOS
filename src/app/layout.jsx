import React from 'react';
import Script from 'next/script';
import { Inter, Plus_Jakarta_Sans, JetBrains_Mono, Noto_Sans_Bengali } from 'next/font/google';
import Providers from '../components/Providers';
import { SITE_URL } from '../lib/site';
import { BRAND, BRAND_TITLE, BRAND_TITLE_TEMPLATE } from '../config/brand';
import '../styles/tokens.css';
import '../index.css';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ['latin'],
  weight: ['600', '700', '800'],
  variable: '--font-display-face',
  display: 'swap',
  preload: false,
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ['latin'],
  weight: ['400', '500', '600', '700'],
  variable: '--font-mono-face',
  display: 'swap',
  preload: false,
});

const notoBengali = Noto_Sans_Bengali({
  subsets: ['bengali'],
  weight: ['400', '500', '600', '700'],
  variable: '--font-bengali',
  display: 'swap',
  preload: false,
});

const SOCIAL_IMAGE = {
  url: '/og/carbonos-og.png',
  width: 1200,
  height: 630,
  alt: `${BRAND.productName} — ${BRAND.promise} Illustrated Earth centred on Bangladesh.`,
};

export const metadata = {
  metadataBase: new URL(SITE_URL),
  applicationName: BRAND.productName,
  title: {
    default: BRAND_TITLE,
    template: BRAND_TITLE_TEMPLATE,
  },
  description:
    'Evidence-driven carbon intelligence for industrial organizations, climate projects, and sustainable supply chains. Measure. Verify. Transform.',
  keywords:
    'CarbonOS, Climate Intelligence, Carbon Accounting, GHG Protocol, ISO 14064, Digital MRV, Bangladesh, Supply Chain Sustainability',
  authors: [{ name: BRAND.productName }],
  robots: 'index, follow',
  icons: {
    icon: [
      { url: '/favicon.svg', type: 'image/svg+xml' },
      { url: '/logo-mark-light.png', type: 'image/png' },
    ],
    apple: '/brand/carbonos-app-icon.svg',
  },
  openGraph: {
    type: 'website',
    siteName: BRAND.productName,
    locale: 'en_US',
    url: '/',
    images: [SOCIAL_IMAGE],
    title: BRAND_TITLE,
    description:
      'Evidence-driven carbon intelligence for industrial organizations, climate projects, and sustainable supply chains.',
  },
  twitter: {
    card: 'summary_large_image',
    images: [SOCIAL_IMAGE.url],
    title: BRAND_TITLE,
    description:
      'Evidence-driven carbon intelligence for industrial organizations, climate projects, and sustainable supply chains.',
  },
};

export const viewport = {
  width: 'device-width',
  initialScale: 1,
};

export default function RootLayout({ children }) {
  const fontVars = `${inter.variable} ${plusJakarta.variable} ${jetbrainsMono.variable} ${notoBengali.variable}`;
  return (
    <html lang="en" className={fontVars} suppressHydrationWarning>
      <head>
        <meta name="referrer" content="strict-origin-when-cross-origin" />
        <Script src="/theme-init.js" strategy="beforeInteractive" />
      </head>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
