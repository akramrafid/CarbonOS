'use client';

// Pieces shared by the desktop sidebar and the mobile drawer, so both present the same navigation.
import React from 'react';
import { useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { navConfig, routeCapability } from '../../config/nav.config';
import { getCapability } from '../../config/capabilities';
import { CapabilityStatus } from '../ui/CapabilityStatus';
import { useWorkspace } from '../../context/WorkspaceContext';

/** Short status for a nav item that is not simply part of the ledger. */
export function NavStatusChip({ capability, isActive = false }) {
  const { i18n } = useTranslation();
  if (!capability) return null;
  return (
    <span className={`ml-auto shrink-0 rounded border px-1.5 py-px text-[11px] font-semibold ${isActive ? 'border-fg-inverse/40 text-fg-inverse' : 'border-status-warning/40 text-status-warning'}`}>
      {getCapability(capability, i18n.language).statusLabel}
    </span>
  );
}

/**
 * Nav groups without items the signed-in role cannot open. When no workspace is loaded the role is unknown,
 * so nothing is hidden; the section itself then explains what access it needs.
 */
export function useNavGroups() {
  const workspace = useWorkspace();
  const permissions = workspace?.permissions;
  return navConfig.groups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => !item.requires || !permissions || permissions.includes(item.requires)),
    }))
    .filter((group) => group.items.length > 0);
}

/** A page whose nav item names a capability states its status on the page itself, not only in the menu. */
export function RouteStatusBanner({ pathname }) {
  const id = routeCapability(pathname || '');
  return id ? <CapabilityStatus id={id} withNote className="mb-4" /> : null;
}

/** Renders children with the current `?section=` value. Must sit inside <Suspense>. */
export function WithActiveSection({ children }) {
  const params = useSearchParams();
  return children(params?.get('section') || null);
}

const ROLE_LABELS = {
  org_owner: 'Owner',
  esg_admin: 'ESG admin',
  data_contributor: 'Data contributor',
  facility_manager: 'Facility manager',
  auditor: 'Auditor',
  sustainability_controller: 'Reviewer',
  external_reviewer: 'External reviewer',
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
    ? t('nav.workspaceStatus.offlineDemo', 'Demo data, offline on this device')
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
