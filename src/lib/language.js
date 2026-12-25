export const LANGUAGE_COOKIE = 'carbonos-lang';

/** @returns {'en' | 'bn'} */
export const normalizeLanguage = (value) => (String(value || '').startsWith('bn') ? 'bn' : 'en');

/** The language in a `document.cookie` text, or null when nothing was chosen. */
export function readLanguageCookie(cookies) {
  const value = String(cookies || '').split('; ').find((c) => c.startsWith(`${LANGUAGE_COOKIE}=`))?.slice(LANGUAGE_COOKIE.length + 1);
  return value ? normalizeLanguage(value) : null;
}
