import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import { LANGUAGE_COOKIE, normalizeLanguage, readLanguageCookie } from './lib/language.js';

// The texts are one file per language (src/content/ui). The page's own language arrives with the page
// (components/texts); the other one is fetched before a switch, so no half-translated page is ever shown.
const TEXTS = { en: () => import('./content/ui/en.js'), bn: () => import('./content/ui/bn.js') };

if (!i18n.isInitialized) {
  i18n.use(initReactI18next).use({
    type: 'backend',
    read: (language, _namespace, done) => { TEXTS[normalizeLanguage(language)]().then((texts) => done(null, texts.default), (error) => done(error, null)); },
  }).init({
    resources: {},
    partialBundledLanguages: true,
    fallbackLng: false, // both files have the same keys (tests/js/uiTexts.test.mjs)
    initAsync: false, // a language that is already here is used at once, also in the first render
    interpolation: { escapeValue: false }, // React escapes
  });
  // Remember the choice for the server, which renders the next page in it, and keep <html lang> in step.
  i18n.on('languageChanged', (lng) => {
    if (typeof document === 'undefined') return;
    const language = normalizeLanguage(lng);
    document.documentElement.lang = language;
    document.cookie = `${LANGUAGE_COOKIE}=${language}; path=/; max-age=31536000; SameSite=Lax`;
  });
  if (typeof window !== 'undefined') {
    // A page that the browser kept (Back, Forward) or another tab may still be in the language chosen before.
    const followChoice = () => {
      const chosen = readLanguageCookie(document.cookie);
      if (document.visibilityState === 'visible' && chosen && chosen !== i18n.language) i18n.changeLanguage(chosen);
    };
    window.addEventListener('pageshow', followChoice);
    document.addEventListener('visibilitychange', followChoice);
    // Once the page has settled, the other language is fetched too: a later switch is immediate, also without a network.
    window.addEventListener('load', () => setTimeout(() => i18n.loadLanguages(['en', 'bn']), 3000), { once: true });
  }
}

/** The texts of one language, given to i18next before anything is rendered in it. */
export const addTexts = (language, texts) => i18n.addResourceBundle(language, 'translation', texts);

/** One instance per request on the server (requests in different languages overlap); the shared one in the browser. */
export function i18nFor(language) {
  if (typeof window === 'undefined') return i18n.cloneInstance({ lng: language });
  if (i18n.language !== language) i18n.changeLanguage(language);
  return i18n;
}

export default i18n;
