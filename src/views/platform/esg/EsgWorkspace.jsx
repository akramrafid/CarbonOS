'use client';

// ESG workspace: sign-in, organization selection and the accounting workflow sections.
// The section comes from `?section=` (see config/workspaceSections), so every section has its own URL.
// Role checks here only hide controls; the API enforces every permission.
import { useCallback, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import i18n from '../../../i18n';
import { resolveSection } from '../../../config/workspaceSections';
import { usePublishWorkspace } from '../../../context/WorkspaceContext';
import { loadReviewQueue } from './reviewQueue';
import WorkspaceSection from './WorkspaceSection';
import { esgGet, esgSend, clearEsgSession, hasEsgToken, setEsgSession } from '../../../lib/esgApi';
import {
  authConfigured,
  expireStoredDemoSession,
  completeSignIn,
  loadSession,
  resetDemoSession,
  resumeDemo,
  signIn,
  signOut,
  switchDemoPersona,
} from '../../../lib/esgAuth';
import { Button, Input, Notice, Panel, Select, useAction } from './ui';
import { DemoSessionBanner, DisconnectedWorkspacePanel, ESG_PERMS } from './DemoSessionControls';
import { PageHeader } from '../../../components/ui/PageHeader';

const ORG_KEY = 'carbonos.esg.org';

const SECTION_GROUP_LABELS = {
  accounting: 'Accounting & governance',
  intelligence: 'Intelligence & planning',
  administration: 'Administration',
};

const INVITE_KEY = 'carbonos.esg.invite';

function safeStorage(fn) {
  try { return fn(); } catch { return null; }
}

export default function EsgWorkspace() {
  const [user, setUser] = useState(undefined); // undefined = loading, null = signed out / offline
  const [me, setMe] = useState(null);
  const [orgs, setOrgs] = useState(null);
  const [orgId, setOrgId] = useState(null);
  const [ref, setRef] = useState({ types: null, periods: null, facilities: null });
  const [reviewQueue, setReviewQueue] = useState(null);
  const action = useAction();
  const { t } = useTranslation();
  const searchParams = useSearchParams();
  const section = resolveSection(searchParams.get('section'));
  // A new filter set remounts the section. These keys only record what an open section already shows, so keyboard focus
  // and unsaved input survive them.
  const sectionQuery = [...searchParams].filter(([key]) => !['view', 'bill', 'step', 'period', 'facility'].includes(key)).join('&');

  const [loadError, setLoadError] = useState(null);
  const [bootstrapError, setBootstrapError] = useState(null);
  const [sessionExpired, setSessionExpired] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);

  const handleExpiredSession = useCallback(() => {
    expireStoredDemoSession();
    clearEsgSession();
    setUser(null);
    setMe(null);
    setOrgs(null);
    setOrgId(null);
    setLoadError(null);
    setSessionExpired(true);
    setBootstrapError(null);
  }, []);

  useEffect(() => {
    window.addEventListener('carbonos:esg:session-expired', handleExpiredSession);
    return () => window.removeEventListener('carbonos:esg:session-expired', handleExpiredSession);
  }, [handleExpiredSession]);

  const loadOrgs = useCallback(async () => {
    let list;
    try {
      list = await esgGet('/api/esg/organizations');
    } catch (e) {
      if (e?.status === 401) {
        handleExpiredSession();
        return;
      }
      setLoadError(e.message);
      return;
    }
    setOrgs(list);
    const saved = safeStorage(() => localStorage.getItem(ORG_KEY));
    const pick = list.find((o) => o.id === saved)?.id || list[0]?.id || null;
    setEsgSession({ organizationId: pick });
    setOrgId(pick);
  }, [handleExpiredSession]);

  // Seed the active org directly from the server's /api/esg/demo/session response so the workspace header,
  // demo banner and reference queries start immediately while /me and /organizations verify in parallel.
  const primeFromDemoSession = useCallback((u) => {
    const d = u?.demoSession;
    if (!d?.tenant_id) return;
    const persona = d.active_persona || 'owner';
    const role = d.personas?.[persona]?.role || d.role;
    const sub = d.personas?.[persona]?.sub;
    if (!role) return;
    setOrgs((prev) => prev || [{ id: d.tenant_id, name: d.organization_name || 'Demo Enterprise', role, is_demo: Boolean(d.is_demo) }]);
    setOrgId((prev) => prev || d.tenant_id);
    if (sub) setMe((prev) => prev || { sub });
  }, []);

  // /me and /organizations are independent reads, so they are requested together. False if the session expired.
  const loadMeAndOrgs = useCallback(async () => {
    const [meResult, orgsResult] = await Promise.allSettled([esgGet('/api/esg/me'), loadOrgs()]);
    if (meResult.status === 'fulfilled') setMe(meResult.value);
    const failure = [meResult, orgsResult].find((r) => r.status === 'rejected')?.reason;
    if (failure?.status === 401) {
      handleExpiredSession();
      return false;
    }
    if (failure) setLoadError(failure.message);
    return true;
  }, [handleExpiredSession, loadOrgs]);

  const refreshAll = useCallback(async () => {
    let u = null;
    try {
      u = await loadSession();
      setBootstrapError(null);
      setSessionExpired(false);
    } catch (e) {
      setBootstrapError(e?.message || i18n.t('workspace.shell.startFailed'));
    }
    setUser(u);
    if (!u || !hasEsgToken()) return false;
    primeFromDemoSession(u);
    return loadMeAndOrgs();
  }, [loadMeAndOrgs, primeFromDemoSession]);

  const [pendingInvite, setPendingInvite] = useState(null);

  useEffect(() => {
    const invite = new URLSearchParams(window.location.search).get('invite');
    if (invite) {
      safeStorage(() => sessionStorage.setItem(INVITE_KEY, invite));
      window.history.replaceState(null, '', '/platform/esg');
    }
    (async () => {
      if (!(await refreshAll())) return;
      // Require explicit user confirmation before accepting organization invitations
      const pending = safeStorage(() => sessionStorage.getItem(INVITE_KEY));
      if (pending) setPendingInvite(pending);
    })();
  }, [refreshAll]);

  const handleConfirmInvite = async () => {
    if (!pendingInvite) return;
    const token = pendingInvite;
    safeStorage(() => sessionStorage.removeItem(INVITE_KEY));
    setPendingInvite(null);
    await action.run(
      () => esgSend('POST', '/api/esg/invitations/accept', { token }),
      (r) => t('workspace.shell.joined', { name: r.organization_name })
    );
    await loadOrgs();
  };

  const handleDismissInvite = () => {
    safeStorage(() => sessionStorage.removeItem(INVITE_KEY));
    setPendingInvite(null);
  };

  const loadRef = useCallback(async () => {
    if (!orgId) return;
    const [types, periods, facilities] = await Promise.all([
      esgGet('/api/esg/activity-types'), esgGet('/api/esg/periods?limit=200'), esgGet('/api/esg/facilities?limit=200'),
    ].map((p) => p.catch(() => null)));
    setRef({ types, periods: periods?.items || [], facilities: facilities?.items || [] });
  }, [orgId]);
  // Refresh shared reference data on every section change so new facilities/periods appear everywhere.
  useEffect(() => { loadRef(); }, [loadRef, section.id]);

  // Review-queue counts for the shell; loaded after critical reference data so badge queries never contend
  // with periods/facilities on initial mount.
  const refReady = ref.periods !== null && ref.facilities !== null;
  useEffect(() => {
    if (!orgId || !refReady || !hasEsgToken()) return undefined;
    let live = true;
    loadReviewQueue(esgGet).then((queue) => { if (live) setReviewQueue(queue); });
    return () => { live = false; };
  }, [orgId, refReady, section.id]);

  const activeOrg = orgs?.find((o) => o.id === orgId) || null;
  const activePerms = activeOrg ? ESG_PERMS[activeOrg.role] || [] : [];
  usePublishWorkspace(activeOrg ? {
    organizationId: activeOrg.id,
    organizationName: activeOrg.name,
    role: activeOrg.role,
    permissions: activePerms,
    isDemo: Boolean(user?.isDemo || activeOrg.is_demo),
    isOfflineDemo: Boolean(user?.isOfflineDemo),
    connection: loadError ? 'unreachable' : 'connected',
    reviewQueue,
  } : null);

  const switchOrg = (id) => {
    setEsgSession({ organizationId: id });
    safeStorage(() => localStorage.setItem(ORG_KEY, id));
    setOrgId(id);
    setReviewQueue(null);
    setRef({ types: null, periods: null, facilities: null });
  };

  const createOrg = async (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const org = await action.run(() => esgSend('POST', '/api/esg/organizations', { name: f.get('name'), is_demo: f.get('is_demo') === 'on' }),
      t('workspace.shell.created'));
    if (org) { safeStorage(() => localStorage.setItem(ORG_KEY, org.id)); await loadOrgs(); }
  };

  const handlePersonaChange = async (newPersona) => {
    try {
      switchDemoPersona(newPersona);
      await refreshAll();
      await loadRef();
    } catch (err) {
      setLoadError(err.message);
    }
  };

  const handleResetDemo = async () => {
    setRef({ types: null, periods: null, facilities: null }); // the new records have new ids, so the section starts again
    await action.run(async () => {
      try {
        await resetDemoSession();
        await refreshAll();
      } finally {
        await loadRef();
      }
    }, t('workspace.demoBanner.resetDone'));
  };

  const shell = (children) => (
    <div className="w-full min-w-0 mx-auto max-w-7xl space-y-4">
      <PageHeader
        title={t(section.labelKey, section.label)}
        description={t(`${section.labelKey}Summary`, section.summary)}
        badge={t(`nav.groups.${section.group}`, SECTION_GROUP_LABELS[section.group])}
        secondaryActions={
          user ? (
            <div className="flex items-center gap-3 text-sm text-fg-secondary">
              <span>{user.isDemo ? t(`workspace.person.${user.activePersona}`) : user.name}</span>
              <Button variant="secondary" onClick={signOut}>{t('workspace.settings.signOut', 'Sign out')}</Button>
            </div>
          ) : null
        }
      />
      <Notice error={action.error || loadError} message={action.message} />
      {pendingInvite && (
        <aside aria-label={t('workspace.shell.inviteLabel')} className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
          <span className="text-fg-primary font-medium">
            {t('workspace.shell.inviteBody')}
          </span>
          <div className="flex items-center gap-2">
            <Button size="sm" onClick={handleConfirmInvite} disabled={action.busy}>{t('workspace.shell.inviteAccept')}</Button>
            <Button size="sm" variant="secondary" onClick={handleDismissInvite} disabled={action.busy}>{t('workspace.shell.inviteDismiss')}</Button>
          </div>
        </aside>
      )}
      {children}
    </div>
  );

  const handleOpenDemo = async () => {
    resumeDemo();
    setSessionExpired(false);
    setBootstrapError(null);
    setLoadError(null);
    try {
      await refreshAll();
    } catch (e) {
      setBootstrapError(e?.message || i18n.t('workspace.shell.startFailed'));
    }
  };

  if (user === undefined) {
    // Without a sign-in service this can only be a demonstration, so say so at once instead of after it has opened.
    return shell(<>{!authConfigured && <DemoSessionBanner />}<p role="status" className="text-fg-secondary">{t('workspace.shell.opening')}</p></>);
  }

  if (!user) {
    return shell(
      <DisconnectedWorkspacePanel
        sessionExpired={sessionExpired}
        bootstrapError={bootstrapError}
        authConfigured={authConfigured}
        onOpenDemo={handleOpenDemo}
        onSignIn={signIn}
      />,
    );
  }

  if (orgs && orgs.length === 0) {
    return shell(
      <Panel title={t('workspace.shell.createTitle')} description={t('workspace.shell.createBody')}>
        <form onSubmit={createOrg} className="grid gap-3 sm:grid-cols-[1fr_auto_auto] sm:items-end">
          <Input label={t('workspace.shell.createName')} name="name" required maxLength={200} />
          <label className="flex items-center gap-2 text-sm text-fg-secondary"><input type="checkbox" name="is_demo" /> {t('workspace.shell.createDemo')}</label>
          <Button type="submit" disabled={action.busy}>{t('workspace.shell.create')}</Button>
        </form>
      </Panel>,
    );
  }

  const org = orgs?.find((o) => o.id === orgId);
  if (!org) return shell(<p role="status" className="text-fg-secondary">{t('workspace.shell.openingOrgs')}</p>);
  const perms = ESG_PERMS[org.role] || [];
  const isDemoWorkspace = Boolean(user?.isDemo || org.is_demo);
  // Filters handed over in the URL, e.g. the review queue's ?status=SUBMITTED.
  const initialFilters = { status: searchParams.get('status') || '', facility: searchParams.get('facility') || '', period: searchParams.get('period') || '' };

  return shell(
    <>
      {(user?.isDemo || org.is_demo) && (
        <DemoSessionBanner
          user={user}
          confirmReset={confirmReset}
          busy={action.busy}
          onPersonaChange={handlePersonaChange}
          onRequestReset={() => setConfirmReset(true)}
          onConfirmReset={async () => {
            setConfirmReset(false);
            await handleResetDemo();
          }}
          onCancelReset={() => setConfirmReset(false)}
        />
      )}

      <div className="flex flex-wrap items-end gap-4">
        {orgs.length > 1
          ? <div className="w-full sm:w-72"><Select label={t('workspace.shell.organization')} value={orgId} onChange={(e) => switchOrg(e.target.value)} options={orgs.map((o) => [o.id, o.name])} /></div>
          : <p className="text-lg text-fg-primary">{org.name}</p>}
        <span className="rounded bg-bg-muted px-2 py-1 font-mono text-[11px] text-fg-secondary">
          {t('workspace.role', 'Role')}: {t(`nav.roles.${org.role}`, org.role)}
        </span>
        {org.is_demo && !user?.isDemo && (
          <span className="rounded bg-amber-500/20 px-2 py-1 font-mono text-[11px] text-amber-800 dark:text-amber-300">{t('workspace.shell.demoTag')}</span>
        )}
      </div>

      <div key={orgId + section.id + sectionQuery} className="min-w-0" data-workspace-section={section.id}>
        {/* Panels pick their default period when they mount, so mount them only once periods and facilities have
            loaded (a deep link can arrive before they have). */}
        {ref.periods === null || ref.facilities === null ? (
          <p role="status" className="text-sm text-fg-secondary">{t('workspace.loadingData', 'Loading workspace data…')}</p>
        ) : (
        <WorkspaceSection
          section={section}
          org={org}
          me={me}
          perms={perms}
          refData={ref}
          isDemoWorkspace={isDemoWorkspace}
          initialFilters={initialFilters}
          onPeriodsChanged={loadRef}
          onSignOut={signOut}
        />
        )}
      </div>
    </>,
  );
}

export function EsgCallback() {
  const router = useRouter();
  const [error, setError] = useState(null);
  useEffect(() => {
    completeSignIn().then(() => router.replace('/platform/esg'), (e) => setError(e.message));
  }, [router]);
  return (
    <div className="mx-auto max-w-xl px-4 pt-16">
      {error ? <p role="alert" className="text-red-700 dark:text-red-300">Sign-in failed: {error}</p> : <p role="status" className="text-fg-secondary">Completing sign-in…</p>}
    </div>
  );
}
