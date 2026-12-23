'use client';

import { Suspense, useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { useRouter, useSearchParams } from 'next/navigation';
import { I18nextProvider, useTranslation } from 'react-i18next';
import { ThemeProvider } from '../context/ThemeContext';
import ErrorBoundary from './ErrorBoundary';
import OfflineBanner from './OfflineBanner';
import { i18nFor } from '../i18n';
import { translateFormMessages } from '../lib/formMessages';
import { PRESENTING_KEY } from '../lib/presenting';
import { safeGetItem, safeRemoveItem } from '../lib/safeStorage';

// Only the file of the page's language is downloaded, together with the other scripts of the page.
const TEXTS = { en: dynamic(() => import('./texts/En')), bn: dynamic(() => import('./texts/Bn')) };

const Presentation = dynamic(() => import('./Presentation'), { ssr: false });

/** Presentation mode starts at ?present=<step> and lasts for this browser tab until it is ended. */
function Presenting() {
  const asked = useSearchParams().get('present');
  const [first, setFirst] = useState(null);
  useEffect(() => {
    const reached = safeGetItem(PRESENTING_KEY, null, 'session');
    if (asked !== null || reached !== null) setFirst((now) => now ?? (Number(reached) || 0));
  }, [asked]);
  if (first === null) return null;
  return <Presentation first={first} onEnd={() => { safeRemoveItem(PRESENTING_KEY, 'session'); setFirst(null); }} />;
}

/** What is not drawn by React: the browser's form messages, and the tab title, which the server writes. */
function BrowserTexts({ language }) {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const now = i18n.language;
  const [shown, setShown] = useState(language);
  useEffect(() => translateFormMessages(t), [t]);
  useEffect(() => { if (now !== shown) { setShown(now); router.refresh(); } }, [now, shown, router]);
  return null;
}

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
            <BrowserTexts language={first} />
            <OfflineBanner />
            {children}
            <Suspense fallback={null}><Presenting /></Suspense>
          </ThemeProvider>
        </ErrorBoundary>
      </InLanguage>
    </Texts>
  );
}

export default Providers;
