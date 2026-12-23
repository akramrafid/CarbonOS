'use client';

import { useState } from 'react';
import { I18nextProvider } from 'react-i18next';
import { ThemeProvider } from '../context/ThemeContext';
import ErrorBoundary from './ErrorBoundary';
import OfflineBanner from './OfflineBanner';
import { i18nFor } from '../i18n';

export function Providers({ children, language = 'en' }) {
  const [i18n] = useState(() => i18nFor(language));
  return (
    <I18nextProvider i18n={i18n}>
      <ErrorBoundary>
        <ThemeProvider>
          <OfflineBanner />
          {children}
        </ThemeProvider>
      </ErrorBoundary>
    </I18nextProvider>
  );
}

export default Providers;
