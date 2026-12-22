export const LANGUAGE_COOKIE = 'carbonos-lang';

/** @returns {'en' | 'bn'} */
export const normalizeLanguage = (value) => (String(value || '').startsWith('bn') ? 'bn' : 'en');
