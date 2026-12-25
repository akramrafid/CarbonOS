'use client';

// Pieces shared by the desktop sidebar and the mobile drawer, so both present the same navigation.
import { useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { navConfig, routeCapability } from '../../config/nav.config';
import { canFollow } from '../../config/workspaceSections';
import { getCapability } from '../../config/capabilities';
import { CapabilityStatus } from '../ui/CapabilityStatus';
import { useWorkspace } from '../../context/WorkspaceContext';

/** Short status for a nav item that is not simply part of the ledger. */
export function NavStatusChip({ capability }) {
  const { i18n } = useTranslation();
  const state = capability && getCapability(capability, i18n.language);
  // "Works, not independently verified" is too long for a menu; the page itself says it under its title.
  if (!state || state.status === 'IMPLEMENTED_UNVERIFIED') return null;
  return <span className="ml-auto shrink-0 text-caption text-status-warning">{state.statusLabel}</span>;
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
      items: group.items.filter((item) => canFollow(item, permissions)),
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

/** Organisation, role and data status for the current workspace, or a neutral note when none is loaded. */
export function WorkspaceStatusCard() {
  const { t } = useTranslation();
  const workspace = useWorkspace();
  if (!workspace) return <p className="text-caption text-fg-muted">{t('nav.workspaceStatus.none')}</p>;
  const data = workspace.isOfflineDemo ? 'offlineDemo' : workspace.isDemo ? 'demo' : 'live';
  return (
    <div className="min-w-0 text-caption" data-workspace-status={workspace.isDemo ? 'demo' : 'live'}>
      <p className="truncate font-semibold text-fg-primary" title={workspace.organizationName}>{workspace.organizationName}</p>
      <p className="text-fg-muted">{t(`nav.roles.${workspace.role}`)}</p>
      <p className={workspace.isDemo ? 'text-status-warning' : 'text-fg-muted'}>{t(`nav.workspaceStatus.${data}`)}</p>
    </div>
  );
}
