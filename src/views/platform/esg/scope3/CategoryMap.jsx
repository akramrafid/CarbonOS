'use client';

// All fifteen Scope 3 categories at once: filled where the service found records, outlined where nothing is recorded.
import { useTranslation } from 'react-i18next';
import { formatTonnes } from '../../../../lib/format';
import { CATEGORIES_BN, serviceName } from '../../../../content/workspace/serviceNames';

export function CategoryMap({ categories, names = false }) {
  const { t, i18n } = useTranslation();
  const name = (c) => serviceName(CATEGORIES_BN, c.category, c.title, i18n.language);
  const used = categories.filter((c) => c.status !== 'NOT_RECORDED').length;
  return (
    <figure className="space-y-2" data-scope3-categories={used}>
      <figcaption className="text-ui text-fg-secondary">{t('workspace.s3Page.used', { used, all: categories.length })}. {t('workspace.s3.notZero')}</figcaption>
      <ul aria-label={t('workspace.s3Page.byCategory')} className={`grid gap-1.5 text-caption tabular-nums ${names ? 'sm:grid-cols-3 xl:grid-cols-5' : 'max-w-md grid-cols-5'}`}>
        {categories.map((c, i) => {
          const recorded = c.status !== 'NOT_RECORDED';
          return (
            <li key={c.category} title={name(c)} data-category-status={c.status}
              className={`${names ? 'min-h-[52px]' : 'min-h-[36px]'} rounded-sm px-2 py-1.5 ${recorded ? 'border-2 border-scope-3 bg-scope-3/15 font-semibold text-fg-primary' : 'border border-dashed border-border-strong text-fg-secondary'}`}>
              {names ? name(c) : i + 1}<span className="sr-only">{names ? '' : `. ${name(c)}`}: {t(`workspace.status.${c.status}`)}</span>
              {names && recorded && <span className="block">{c.emissions_kg === null ? t(`workspace.status.${c.status}`) : formatTonnes(c.emissions_kg)}</span>}
            </li>
          );
        })}
      </ul>
    </figure>
  );
}
