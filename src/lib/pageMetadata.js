// The tab title in the language of the page. Server only: it reads the visitor's language cookie.
import { cookies } from 'next/headers';
import { BRAND, SOCIAL_IMAGE } from '../config/brand';
import { resolveSection } from '../config/workspaceSections';
import bn from '../content/ui/bn';
import en from '../content/ui/en';
import { PAGE_TITLES } from '../content/pageTitles';
import { LANGUAGE_COOKIE, normalizeLanguage } from './language';

const isBangla = async () => normalizeLanguage((await cookies()).get(LANGUAGE_COOKIE)?.value) === 'bn';

/** `generateMetadata` of a public page. */
export const pageMetadata = (path, description) => async () => {
  const title = PAGE_TITLES[path][(await isBangla()) ? 1 : 0];
  if (path === 'retired') return { title, robots: { index: false } };
  return { title, description, alternates: { canonical: path }, openGraph: { title: `${title} | ${BRAND.productName}`, description, url: path, images: [SOCIAL_IMAGE] } };
};

/** `generateMetadata` of the workspace: the name of the open section. */
export const workspaceMetadata = async ({ searchParams }) => {
  const { labelKey } = resolveSection((await searchParams).section);
  return { title: labelKey.split('.').reduce((node, key) => node[key], (await isBangla()) ? bn : en) };
};
