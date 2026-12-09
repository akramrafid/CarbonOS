'use client';

// Pieces shared by the desktop sidebar and the mobile drawer, so both present the same navigation.
import React from 'react';
import { useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { navConfig, NAV_STATUS, routeStatus } from '../../config/nav.config';
import { useWorkspace } from '../../context/WorkspaceContext';

/** Availability chip for a nav item; nothing for available items. */
export function NavStatusChip({ status, isActive = false }) {
  const { t } = useTranslation();
  const meta = NAV_STATUS[status];
  if (!meta) return null;
  const tone = isActive
    ? 'border-fg-inverse/30 text-fg-inverse'
    : status === 'planned'
      ? 'border-border-subtle text-fg-muted'
      : 'border-status-warning/40 text-status-warning';
  return (
    <span className={`ml-auto shrink-0 rounded border px-1.5 py-px font-mono text-[10px] font-semibold uppercase tracking-wide ${tone}`}>
      {t(meta.labelKey, meta.label)}
    </span>
  );
}

/**
 * Groups for one app, without items the signed-in role cannot open. When no workspace is loaded the role is unknown,
 * so nothing is hidden; the section itself then explains what access it needs.
 */
export function useNavGroups(app) {
  const workspace = useWorkspace();
  const permissions = workspace?.permissions;
  return navConfig.groups
    .filter((group) => group.app === app)
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => !item.requires || !permissions || permissions.includes(item.requires)),
    }))
    .filter((group) => group.items.length > 0);
}

/** Renders children with the current `?section=` value. Must sit inside <Suspense>. */
/** A page whose nav item carries a status says so on the page itself, not only in the sidebar. */
export function RouteStatusBanner({ pathname }) {
  const { t } = useTranslation();
  const meta = NAV_STATUS[routeStatus(pathname || '')];
  if (!meta?.notice) return null;
  return (
    <p role="note" data-route-status className="mb-3 rounded-lg border border-status-warning/40 bg-status-warning/10 px-3 py-2 text-xs text-fg-primary">
      {t(meta.noticeKey, meta.notice)}
    </p>
  );
}

export function WithActiveSection({ children }) {
  const params = useSearchParams();
  return children(params?.get('section') || null);
}

export function AppSwitcher({ app, onChange }) {
  const { t } = useTranslation();
  return (
    <div role="group" aria-label={t('nav.apps.switcher', 'Application')} className="grid grid-cols-2 gap-1 rounded-lg border border-border-subtle bg-bg-muted p-1">
      {navConfig.apps.map((option) => (
        <button
          key={option.id}
          type="button"
          onClick={() => onChange(option.id)}
          aria-pressed={app === option.id}
          title={option.description}
          className={`min-h-[36px] rounded-md px-2 text-xs font-semibold transition-colors focus-ring-standard ${
            app === option.id
              ? 'border border-border-subtle bg-bg-surface text-fg-primary shadow-sm'
              : 'text-fg-muted hover:text-fg-primary'
          }`}
        >
          {t(option.labelKey, option.label)}
        </button>
      ))}
    </div>
  );
}

const ROLE_LABELS = {
  org_owner: 'Owner',
  esg_admin: 'ESG admin',
  data_contributor: 'Data contributor',
  facility_manager: 'Facility manager',
  auditor: 'Reviewer',
  executive_viewer: 'Viewer',
  supplier_collaborator: 'Supplier',
};

export function roleLabel(role) {
  return ROLE_LABELS[role] || role || '—';
}

/** Organisation, role and data status for the current workspace, or a neutral note when none is loaded. */
export function WorkspaceStatusCard() {
  const { t } = useTranslation();
  const workspace = useWorkspace();
  if (!workspace) {
    return <p className="text-[11px] leading-snug text-fg-muted">{t('nav.workspaceStatus.none', 'No workspace open')}</p>;
  }
  const dataLabel = workspace.isOfflineDemo
    ? t('nav.workspaceStatus.offlineDemo', 'Offline demo data')
    : workspace.isDemo
      ? t('nav.workspaceStatus.demo', 'Demo data')
      : t('nav.workspaceStatus.live', 'Organisation data');
  return (
    <div className="min-w-0 text-[11px] leading-snug" data-workspace-status={workspace.isDemo ? 'demo' : 'live'}>
      <p className="truncate font-semibold text-fg-primary" title={workspace.organizationName}>{workspace.organizationName}</p>
      <p className="truncate text-fg-muted">
        {t(`nav.roles.${workspace.role}`, roleLabel(workspace.role))} · <span className={workspace.isDemo ? 'text-status-warning' : 'text-accent'}>{dataLabel}</span>
      </p>
    </div>
  );
}
