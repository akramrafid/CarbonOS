'use client';

import React from 'react';
import { MotionConfig, LazyMotion, domMax } from 'framer-motion';
import { ThemeProvider } from '../context/ThemeContext';
import { ToastProvider } from '../context/ToastContext';
import ErrorBoundary from './ErrorBoundary';
import OfflineBanner from './OfflineBanner';
import '../i18n';

export function Providers({ children }) {
  return (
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
  );
}

export default Providers;
