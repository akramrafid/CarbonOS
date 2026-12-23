'use client';

import { useState } from 'react';
import dynamic from 'next/dynamic';
import { I18nextProvider } from 'react-i18next';
import { ThemeProvider } from '../context/ThemeContext';
import ErrorBoundary from './ErrorBoundary';
import OfflineBanner from './OfflineBanner';
import { i18nFor } from '../i18n';

// Only the file of the page's language is downloaded, together with the other scripts of the page.
const TEXTS = { en: dynamic(() => import('./texts/En')), bn: dynamic(() => import('./texts/Bn')) };

function InLanguage({ language, children }) {
  const [i18n] = useState(() => i18nFor(language));
  return <I18nextProvider i18n={i18n}>{children}</I18nextProvider>;
}

export function Providers({ children, language = 'en' }) {
  const [first] = useState(language); // a later switch does not remount the page: i18next has both languages by then
  const Texts = TEXTS[first];
  return (
    <Texts>
      <InLanguage language={first}>
        <ErrorBoundary>
          <ThemeProvider>
            <OfflineBanner />
            {children}
          </ThemeProvider>
        </ErrorBoundary>
      </InLanguage>
    </Texts>
  );
}

export default Providers;
