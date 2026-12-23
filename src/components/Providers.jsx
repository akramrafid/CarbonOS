'use client';

import { Suspense, useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { usePathname, useSearchParams } from 'next/navigation';
import { I18nextProvider, useTranslation } from 'react-i18next';
import { ThemeProvider } from '../context/ThemeContext';
import ErrorBoundary from './ErrorBoundary';
import OfflineBanner from './OfflineBanner';
import { i18nFor } from '../i18n';
import { BRAND_TITLE_TEMPLATE } from '../config/brand';
import { resolveSection, WORKSPACE_PATH } from '../config/workspaceSections';
import { PAGE_TITLES } from '../content/pageTitles';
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

/**
 * What is not drawn by React: the browser's form messages, and the tab title after a change of language. The server
 * writes the title of a page it sends. Asking it again (router.refresh) lost the way of a visitor who changed the
 * language and at once followed a link: Firefox and Safari's engine cancel the request, and Next.js then reopens the old page.
 */
function BrowserTexts() {
  const { t, i18n } = useTranslation();
  const path = usePathname();
  const section = useSearchParams().get('section');
  const bangla = i18n.language === 'bn';
  useEffect(() => translateFormMessages(t), [t]);
  useEffect(() => {
    const names = PAGE_TITLES[path] ?? (PAGE_TITLES.retired.some((name) => document.title.startsWith(name)) ? PAGE_TITLES.retired : null);
    const title = path === WORKSPACE_PATH ? t(resolveSection(section).labelKey) : names?.[bangla ? 1 : 0];
    if (title) document.title = BRAND_TITLE_TEMPLATE.replace('%s', title);
  }, [t, bangla, path, section]);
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
            <OfflineBanner />
            {children}
            <Suspense fallback={null}><BrowserTexts /><Presenting /></Suspense>
          </ThemeProvider>
        </ErrorBoundary>
      </InLanguage>
    </Texts>
  );
}

export default Providers;
