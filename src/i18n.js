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
    saveMissing: true, // reports a missing text where the tests look for errors, instead of only showing its key
    missingKeyHandler: (_languages, _namespace, key) => console.error(`No text for ${key}`),
  });
  i18n.on('languageChanged', (lng) => {
    if (typeof document !== 'undefined') document.documentElement.lang = normalizeLanguage(lng);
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

/**
 * The reader's choice of a language. It is remembered before the texts are fetched: a link followed at once must open
 * in the chosen language too. The server renders the next page from this cookie.
 * The Bangla letters are fetched before the switch, for at most a second: a page never changes its font afterwards.
 */
export async function chooseLanguage(language) {
  document.cookie = `${LANGUAGE_COOKIE}=${normalizeLanguage(language)}; path=/; max-age=31536000; SameSite=Lax`;
  if (normalizeLanguage(language) === 'bn') {
    await Promise.race([document.fonts.load("1em 'CarbonOS Bangla'", 'ক'), new Promise((resolve) => setTimeout(resolve, 1000))]).catch(() => {});
  }
  // Somebody may have chosen again while waiting.
  return i18n.changeLanguage(readLanguageCookie(document.cookie) ?? language);
}

/** One instance per request on the server (requests in different languages overlap); the shared one in the browser. */
export function i18nFor(language) {
  if (typeof window === 'undefined') return i18n.cloneInstance({ lng: language });
  if (i18n.language !== language) i18n.changeLanguage(language);
  return i18n;
}

export default i18n;
