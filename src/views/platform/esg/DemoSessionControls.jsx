import { Tabs } from '../../../components/ui/Tabs';
import { Button, Notice, Panel } from './ui';
import { useTranslation } from 'react-i18next';

export function DisconnectedWorkspacePanel({
  sessionExpired,
  bootstrapError,
  authConfigured,
  onOpenDemo,
  onSignIn,
}) {
  const { t } = useTranslation();
  const k = (key) => t(`workspace.disconnected.${key}`);
  return (
    <Panel title={sessionExpired ? k('expiredTitle') : k('title')} description={sessionExpired ? k('expiredBody') : k('body')}>
      {bootstrapError && <Notice error={bootstrapError} />}
      <p className="mt-2 text-sm text-fg-secondary">{k('noFigures')}</p>
      <div className="mt-4 flex flex-wrap gap-3">
        {authConfigured && <Button onClick={onSignIn}>{k('signIn')}</Button>}
        <Button onClick={onOpenDemo}>{authConfigured ? k('openDemo') : sessionExpired ? k('restart') : k('retry')}</Button>
      </div>
    </Panel>
  );
}

// Mirrors ROLE_PERMISSIONS in inference/esg_rag/auth.py. It only hides controls; the API decides.
export const ESG_PERMS = {
  org_owner: ['read', 'write', 'review', 'admin', 'lock'],
  esg_admin: ['read', 'write', 'review', 'admin', 'lock'],
  data_contributor: ['read', 'write'],
  facility_manager: ['read', 'write'],
  auditor: ['read', 'review'],
  sustainability_controller: ['read', 'review', 'lock'],
  external_reviewer: ['read', 'review'],
  executive_viewer: ['read'],
  supplier_collaborator: [],
};

/** Without `user` the workspace is still opening: the notice is already true, the controls need the session. */
export function DemoSessionBanner({
  user,
  confirmReset,
  busy,
  onPersonaChange,
  onRequestReset,
  onConfirmReset,
  onCancelReset,
}) {
  const { t } = useTranslation();
  const k = (key) => t(`workspace.demoBanner.${key}`);
  const dataset = user?.demoSession?.dataset;
  const personas = ['contributor', 'reviewer', 'owner', 'auditor'].filter((id) => user?.demoSession?.personas?.[id]);
  return (
    <aside aria-label={k('label')} className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-block rounded bg-amber-500/20 px-2 py-0.5 text-xs font-semibold text-amber-900 dark:text-amber-200">
              {k('title')}
            </span>
            {user && (
              <span className="text-xs font-medium text-fg-primary" data-demo-runtime={user.isOfflineDemo ? 'offline_local' : 'hosted'}>
                {user.isOfflineDemo ? k('offline') : k('hosted')}
              </span>
            )}
            {dataset && (
              <span className="font-mono text-[11px] text-fg-secondary" data-demo-dataset={dataset.sha256}>
                {k('dataset')} {dataset.version} · SHA-256 {dataset.sha256.slice(0, 12)}…
              </span>
            )}
          </div>
          <p className="text-fg-secondary">
            {k('body')}
          </p>
        </div>
        {user && <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] text-fg-secondary">{k('persona')}</span>
          <Tabs
            tabs={personas.map((id) => ({ id, label: k(id) }))}
            activeTab={user?.activePersona || 'owner'}
            onChange={onPersonaChange}
            size="sm"
          />
          {!confirmReset ? (
            <Button variant="secondary" onClick={onRequestReset} disabled={busy}>
              {k('reset')}
            </Button>
          ) : (
            <div className="flex flex-wrap items-center gap-2" role="group" aria-label={k('confirmGroup')}>
              <span className="text-xs font-medium text-amber-800 dark:text-amber-300">{k('confirmQuestion')}</span>
              <Button variant="primary" size="sm" onClick={onConfirmReset} disabled={busy}>
                {k('confirm')}
              </Button>
              <Button variant="secondary" size="sm" onClick={onCancelReset} disabled={busy}>
                {k('cancel')}
              </Button>
            </div>
          )}
        </div>}
      </div>
    </aside>
  );
}
