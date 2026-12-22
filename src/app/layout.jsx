import React from 'react';
import { cookies } from 'next/headers';
import { Inter, Plus_Jakarta_Sans, JetBrains_Mono, Noto_Sans_Bengali } from 'next/font/google';
import Providers from '../components/Providers';
import { SITE_URL } from '../lib/site';
import { LANGUAGE_COOKIE, normalizeLanguage } from '../lib/language';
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
    'Evidence-linked Scope 1, 2 and 3 accounting for industry in Bangladesh, in English and Bangla. A working prototype; not externally assured.',
  keywords:
    'CarbonOS, Climate Intelligence, Carbon Accounting, GHG Protocol, Bangladesh, Bangla, Supply Chain Sustainability',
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
      'Evidence-linked carbon accounting for industry in Bangladesh, in English and Bangla.',
  },
  twitter: {
    card: 'summary_large_image',
    images: [SOCIAL_IMAGE.url],
    title: BRAND_TITLE,
    description:
      'Evidence-linked carbon accounting for industry in Bangladesh, in English and Bangla.',
  },
};

export const viewport = {
  width: 'device-width',
  initialScale: 1,
};

export default async function RootLayout({ children }) {
  const language = normalizeLanguage((await cookies()).get(LANGUAGE_COOKIE)?.value);
  const fontVars = `${inter.variable} ${plusJakarta.variable} ${jetbrainsMono.variable} ${notoBengali.variable}`;
  return (
    <html lang={language} className={fontVars} suppressHydrationWarning>
      <head>
        <meta name="referrer" content="strict-origin-when-cross-origin" />
        {/* A plain blocking script on purpose: next/script runs it after the first paint, so the page flashed in the
            wrong theme and the workspace moved sideways. */}
        {/* eslint-disable-next-line @next/next/no-sync-scripts */}
        <script src="/theme-init.js" />
      </head>
      <body>
        <Providers language={language}>{children}</Providers>
      </body>
    </html>
  );
}
