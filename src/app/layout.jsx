import React from 'react';
import Script from 'next/script';
import { Inter, Plus_Jakarta_Sans, JetBrains_Mono, Noto_Sans_Bengali } from 'next/font/google';
import Providers from '../components/Providers';
import '../styles/tokens.css';
import '../index.css';

const inter = Inter({
  subsets: ['latin'],
  weight: ['400', '500', '600', '700'],
  variable: '--font-inter',
  display: 'swap',
});

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ['latin'],
  weight: ['600', '700', '800'],
  variable: '--font-display-face',
  display: 'swap',
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ['latin'],
  weight: ['400', '500', '600', '700'],
  variable: '--font-mono-face',
  display: 'swap',
});

const notoBengali = Noto_Sans_Bengali({
  subsets: ['bengali'],
  weight: ['400', '500', '600', '700'],
  variable: '--font-bengali',
  display: 'swap',
  preload: false,
});

export const metadata = {
  title: {
    default: 'CarbonOS | The Climate Intelligence Operating System',
    template: '%s | CarbonOS',
  },
  description:
    'Evidence-driven carbon intelligence for industrial organizations, climate projects, and sustainable supply chains. Measure. Verify. Transform.',
  keywords:
    'CarbonOS, Climate Intelligence, Carbon Accounting, GHG Protocol, ISO 14064, Digital MRV, Bangladesh, Supply Chain Sustainability',
  authors: [{ name: 'CarbonOS' }],
  robots: 'index, follow',
  icons: {
    icon: '/favicon.svg',
    apple: '/brand/carbonos-app-icon.svg',
  },
  openGraph: {
    type: 'website',
    url: 'https://carbon-os-beta.vercel.app/',
    title: 'CarbonOS | The Climate Intelligence Operating System',
    description:
      'Evidence-driven carbon intelligence for industrial organizations, climate projects, and sustainable supply chains.',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'CarbonOS | The Climate Intelligence Operating System',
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
        <link rel="preload" as="image" href="/hero_landscape.webp" type="image/webp" fetchPriority="high" />
        <Script src="/theme-init.js" strategy="beforeInteractive" />
      </head>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
