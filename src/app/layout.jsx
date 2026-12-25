import React from 'react';
import { cookies } from 'next/headers';
import { Inter, Plus_Jakarta_Sans, JetBrains_Mono } from 'next/font/google';
import Providers from '../components/Providers';
import { SITE_URL } from '../lib/site';
import { LANGUAGE_COOKIE, normalizeLanguage } from '../lib/language';
import { BRAND, BRAND_TITLE, BRAND_TITLE_TEMPLATE, SOCIAL_IMAGE } from '../config/brand';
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

/** Asked for early, on Bangla pages only: with `font-display: optional` (tokens.css) the page keeps the font it was
    first drawn with. A font that came later made the page move, by 0.23 where the system's own Bangla letters are wider. */
const BANGLA_FONT = '/fonts/noto-sans-bengali-d8cebde0.woff2';

export default async function RootLayout({ children }) {
  const language = normalizeLanguage((await cookies()).get(LANGUAGE_COOKIE)?.value);
  const fontVars = `${inter.variable} ${plusJakarta.variable} ${jetbrainsMono.variable}`;
  return (
    <html lang={language} className={fontVars} suppressHydrationWarning>
      <head>
        <meta name="referrer" content="strict-origin-when-cross-origin" />
        {/* A plain blocking script on purpose: next/script runs it after the first paint, so the page flashed in the
            wrong theme and the workspace moved sideways. */}
        {/* eslint-disable-next-line @next/next/no-sync-scripts */}
        <script src="/theme-init.js" />
        {language === 'bn' && <link rel="preload" as="font" type="font/woff2" crossOrigin="anonymous" href={BANGLA_FONT} />}
      </head>
      <body>
        <Providers language={language}>{children}</Providers>
      </body>
    </html>
  );
}
