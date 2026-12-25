'use client';

// The one heading of a page: its name, one sentence, and what can be done here. Breadcrumbs show on public pages only;
// in the workspace the command header already says where you are.
import { Fragment, useContext } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { ChevronRight } from '@/components/ui/icons';
import { AppShellContext } from '../../context/WorkspaceContext';

export function PageHeader({ title, description, breadcrumbs = [], actions, badge, align = 'left', className = '' }) {
  const { t } = useTranslation();
  const centered = align === 'center';
  const inShell = useContext(AppShellContext);
  return (
    <header className={`mb-5 w-full ${centered ? 'text-center' : ''} ${className}`}>
      {!inShell && breadcrumbs.length > 0 && (
        <nav aria-label={t('a11y.breadcrumb')} className={`mb-3 flex items-center gap-1.5 text-ui text-fg-secondary ${centered ? 'justify-center' : ''}`}>
          {breadcrumbs.map((crumb, i) => (
            <Fragment key={crumb.path || crumb.label}>
              {i > 0 && <ChevronRight className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
              {i === breadcrumbs.length - 1 ? <span aria-current="page" className="font-medium text-fg-primary">{crumb.label}</span>
                : <Link href={crumb.path} className="rounded hover:text-accent">{crumb.label}</Link>}
            </Fragment>
          ))}
        </nav>
      )}
      <div className={`flex flex-col gap-x-8 gap-y-3 ${centered ? 'items-center' : 'lg:flex-row lg:items-end lg:justify-between'}`}>
        <div className={`min-w-0 ${centered ? 'flex flex-col items-center' : ''}`}>
          {badge && <div className="mb-2">{badge}</div>}
          <h1 tabIndex={-1} className={`font-bold text-fg-primary outline-none ${inShell ? 'text-h2' : 'text-h1'}`}>{title}</h1>
          {description && <p className={`mt-1.5 max-w-prose text-fg-secondary ${inShell ? 'text-ui' : 'text-body'}`}>{description}</p>}
        </div>
        {actions && <div className="flex shrink-0 flex-wrap items-end gap-3">{actions}</div>}
      </div>
    </header>
  );
}

export default PageHeader;
