import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../components/ui/Dialog';
import { StatusChip } from '../../../components/ui/StatusChip';
import { Tabs } from '../../../components/ui/Tabs';
import { Button, Notice, Panel } from './ui';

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
      <p className="text-ui text-fg-secondary">{k('noFigures')}</p>
      <div className="flex flex-wrap gap-3">
        {authConfigured && <Button onClick={onSignIn}>{k('signIn')}</Button>}
        <Button onClick={onOpenDemo}>{authConfigured ? k('openDemo') : sessionExpired ? k('restart') : k('retry')}</Button>
      </div>
    </Panel>
  );
}

// Mirrors ROLE_PERMISSIONS in inference/esg_rag/auth.py. It only hides controls; the API decides.
export const ESG_PERMS = {
  org_owner: ['read', 'operate', 'write', 'review', 'admin', 'lock'],
  esg_admin: ['read', 'operate', 'write', 'review', 'admin', 'lock'],
  data_contributor: ['read', 'operate', 'write'],
  facility_manager: ['read', 'operate', 'write'],
  facility_operator: ['read', 'operate'],
  auditor: ['read', 'operate', 'review'],
  sustainability_controller: ['read', 'operate', 'review', 'lock'],
  external_reviewer: ['read', 'operate', 'review'],
  executive_viewer: ['read'],
  supplier_collaborator: [],
};

/** One strip that says what this data is and lets a visitor act as each role. Without `user` the workspace is still
 *  opening: the notice is already true, and the controls hold their place until the session is there. */
export function DemoSessionBanner({ user, busy, onPersonaChange, onReset }) {
  const { t } = useTranslation();
  const [asking, setAsking] = useState(false);
  const router = useRouter();
  const k = (key) => t(`workspace.demoBanner.${key}`);
  const dataset = user?.demoSession?.dataset;
  const personas = ['contributor', 'reviewer', 'owner', 'auditor', 'supplier'].filter((id) => !user || user.demoSession?.personas?.[id]);
  return (
    <aside aria-label={k('label')} className="mb-5 flex flex-wrap items-center justify-between gap-x-8 gap-y-2 border-b border-border-subtle pb-4">
      <div className="min-w-0 max-w-prose">
        <p className="flex flex-wrap items-center gap-x-3 text-ui">
          <StatusChip tone="waiting" className="!font-semibold">{k('title')}</StatusChip>
          {/* This and the version below keep their room while the session opens, so the page does not move. */}
          <span className={user ? 'text-fg-secondary' : 'invisible'} data-demo-runtime={user && (user.isOfflineDemo ? 'offline_local' : 'hosted')}>{k(user && !user.isOfflineDemo ? 'hosted' : 'offline')}</span>
        </p>
        <p className="mt-0.5 text-caption text-fg-secondary">{k('body')}{' '}{k('dataset')} <span className={dataset ? 'font-mono' : 'invisible font-mono'} data-demo-dataset={dataset?.sha256} title={dataset && `SHA-256 ${dataset.sha256}`}>{dataset?.version ?? '0.0.0'}</span>.</p>
      </div>
      <div className="flex w-full flex-wrap items-center gap-x-3 gap-y-1 sm:w-auto" inert={!user}>
        <span className="text-caption text-fg-secondary">{k('persona')}</span>
        <Tabs label={k('persona')} size="sm" className="max-sm:order-last max-sm:w-full" tabs={personas.map((id) => ({ id, label: k(id) }))} activeTab={user?.activePersona || 'owner'} onChange={onPersonaChange} />
        <Button variant="ghost" size="sm" className="max-sm:hidden" onClick={() => router.push('/?present=1')}>{k('present')}</Button>
        <Button variant="ghost" size="sm" className="max-sm:ml-auto" onClick={() => setAsking(true)} disabled={busy || !user}>{k('reset')}</Button>
      </div>
      {asking && (
        <Dialog title={k('confirmQuestion')} onClose={() => setAsking(false)} footer={(
          <>
            <Button onClick={() => setAsking(false)}>{k('cancel')}</Button>
            <Button variant="primary" onClick={() => { setAsking(false); onReset(); }}>{k('confirm')}</Button>
          </>
        )}>
          <p className="text-ui text-fg-secondary">{k('confirmBody')}</p>
        </Dialog>
      )}
    </aside>
  );
}
