'use client';

import React, { useState } from 'react';
import { I18nextProvider } from 'react-i18next';
import { MotionConfig, LazyMotion, domMax } from 'framer-motion';
import { ThemeProvider } from '../context/ThemeContext';
import { ToastProvider } from '../context/ToastContext';
import ErrorBoundary from './ErrorBoundary';
import OfflineBanner from './OfflineBanner';
import { i18nFor } from '../i18n';

export function Providers({ children, language = 'en' }) {
  const [i18n] = useState(() => i18nFor(language));
  return (
    <I18nextProvider i18n={i18n}>
    <ErrorBoundary>
      <MotionConfig reducedMotion="user">
        <LazyMotion strict features={domMax}>
          <ThemeProvider>
            <ToastProvider>
              <OfflineBanner />
              {children}
            </ToastProvider>
          </ThemeProvider>
        </LazyMotion>
      </MotionConfig>
    </ErrorBoundary>
    </I18nextProvider>
  );
}

export default Providers;
