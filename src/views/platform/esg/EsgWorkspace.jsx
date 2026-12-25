'use client';

// ESG workspace: sign-in, organization selection and the accounting workflow sections.
// The section comes from `?section=` (see config/workspaceSections), so every section has its own URL.
// Role checks here only hide controls; the API enforces every permission.
import { useCallback, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import i18n from '../../../i18n';
import { DEFAULT_SECTION_ID, permissionsOf, resolveSection, sectionHref } from '../../../config/workspaceSections';
import { usePublishWorkspace } from '../../../context/WorkspaceContext';
import { loadReviewQueue } from './reviewQueue';
import { CapabilityStatus } from '../../../components/ui/CapabilityStatus';
import WorkspaceSection, { SectionOpening } from './WorkspaceSection';
import { esgGet, esgSend, clearEsgSession, hasEsgToken, setEsgSession } from '../../../lib/esgApi';
import {
  authConfigured,
  expireStoredDemoSession,
  completeSignIn,
  loadSession,
  personaOrganization,
  resetDemoSession,
  resumeDemo,
  signIn,
  signOut,
  switchDemoPersona,
} from '../../../lib/esgAuth';
import { Button, Failure, Input, Notice, Panel, Select, errorText, useAction } from './ui';
import { LoadingState } from '../../../components/ui/States';
import { DemoSessionBanner, DisconnectedWorkspacePanel, ESG_PERMS } from './DemoSessionControls';
import { PageHeader } from '../../../components/ui/PageHeader';

const ORG_KEY = 'carbonos.esg.org';

const INVITE_KEY = 'carbonos.esg.invite';
const NOT_READ = { types: null, periods: null, facilities: null, error: null };

function safeStorage(fn) {
  try { return fn(); } catch { return null; }
}

const NOTE_ABOVE = { carbon: 'carbon_projects', studio: 'decarbonization_plans', compliance: 'compliance_preparation' };

export default function EsgWorkspace() {
  const [user, setUser] = useState(undefined); // undefined = loading, null = signed out / offline
  const [me, setMe] = useState(null);
  const [orgs, setOrgs] = useState(null);
  const [orgId, setOrgId] = useState(null);
  const [ref, setRef] = useState(NOT_READ);
  const [reviewQueue, setReviewQueue] = useState(null);
  const action = useAction();
  const { t } = useTranslation();
  const router = useRouter();
  const searchParams = useSearchParams();
  const section = resolveSection(searchParams.get('section'));
  // A new filter set remounts the section. These keys only record what an open section already shows, so keyboard focus
  // and unsaved input survive them.
  const sectionQuery = [...searchParams].filter(([key]) => !['view', 'bill', 'step', 'period', 'facility', 'target', 'months', 'framework', 'request', 'site', 'mode'].includes(key)).join('&');

  const [loadError, setLoadError] = useState(null);
  const [bootstrapError, setBootstrapError] = useState(null);
  const [sessionExpired, setSessionExpired] = useState(false);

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
      setLoadError(e);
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
    const id = personaOrganization({ ...d, active_persona: persona });
    // The fictional supplier (P07) is another organization: going there or coming back replaces what is open.
    const apart = d.personas?.supplier?.organization_id;
    const stays = (open) => open && (open === id || ![open, id].includes(apart));
    setOrgs((prev) => (stays(prev?.[0]?.id) ? prev : [{ id, name: d.personas?.[persona]?.organization_name || d.organization_name || 'Demo Enterprise', role, is_demo: Boolean(d.is_demo) }]));
    setOrgId((prev) => (stays(prev) ? prev : id));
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
    if (failure) setLoadError(failure);
    return true;
  }, [handleExpiredSession, loadOrgs]);

  const refreshAll = useCallback(async () => {
    let u = null;
    try {
      u = await loadSession();
      setBootstrapError(null);
      setSessionExpired(false);
    } catch (e) {
      setBootstrapError(e ? errorText(e) : i18n.t('workspace.shell.startFailed'));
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
    // A list that could not be read is not an empty list: it keeps what was read before, or stays unread.
    const [types, periods, facilities] = await Promise.allSettled([
      esgGet('/api/esg/activity-types'), esgGet('/api/esg/periods?limit=200'), esgGet('/api/esg/facilities?limit=200'),
    ]);
    setRef((before) => ({
      types: types.value ?? before.types, periods: periods.value?.items ?? before.periods, facilities: facilities.value?.items ?? before.facilities,
      error: periods.reason || facilities.reason || null,
    }));
  }, [orgId]);
  // Refresh shared reference data on every section change so new facilities/periods appear everywhere.
  useEffect(() => { loadRef(); }, [loadRef, section.id]);

  const activeOrg = orgs?.find((o) => o.id === orgId) || null;
  const activePerms = activeOrg ? permissionsOf(activeOrg, ESG_PERMS) : [];
  // People of single facilities begin with the meters: the Command Center is about the whole organisation.
  const facilityOnly = activePerms.includes('facility_only');
  const elsewhere = facilityOnly && section.id === DEFAULT_SECTION_ID;
  useEffect(() => { if (elsewhere) router.replace(sectionHref('monitoring')); }, [elsewhere, router]);

  // Review-queue counts for the shell; loaded after critical reference data so badge queries never contend
  // with periods/facilities on initial mount.
  const refReady = ref.periods !== null && ref.facilities !== null;
  useEffect(() => {
    if (!orgId || !refReady || facilityOnly || !hasEsgToken()) return undefined; // the queue counts the whole organisation
    let live = true;
    const later = setTimeout(() => loadReviewQueue(esgGet).then((queue) => { if (live) setReviewQueue(queue); }), 700); // the section's own figures come first
    return () => { live = false; clearTimeout(later); };
  }, [orgId, refReady, facilityOnly, section.id]);

  usePublishWorkspace(activeOrg ? {
    organizationId: activeOrg.id,
    organizationName: activeOrg.name,
    role: activeOrg.role,
    permissions: activePerms,
    isDemo: Boolean(user?.isDemo || activeOrg.is_demo),
    isOfflineDemo: Boolean(user?.isOfflineDemo),
    connection: loadError || ref.error ? 'unreachable' : 'connected',
    reviewQueue,
  } : null);

  const switchOrg = (id) => {
    setEsgSession({ organizationId: id });
    safeStorage(() => localStorage.setItem(ORG_KEY, id));
    setOrgId(id);
    setReviewQueue(null);
    setRef(NOT_READ);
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
      if ((newPersona === 'supplier') !== (user?.activePersona === 'supplier')) setRef(NOT_READ); // the periods of one organization never appear in the other
      switchDemoPersona(newPersona);
      await refreshAll();
      await loadRef();
    } catch (err) {
      setLoadError(err);
    }
  };

  const handleResetDemo = async () => {
    setRef(NOT_READ); // the new records have new ids, so the section starts again
    await action.run(async () => {
      try {
        await resetDemoSession();
        await refreshAll();
      } finally {
        await loadRef();
      }
    }, t('workspace.demoBanner.resetDone'));
  };

  // What stops this section from opening at all; anything else that failed is a notice above it.
  const unread = activeOrg ? !refReady && ref.error : loadError;
  const retry = async () => {
    setLoadError(null);
    setRef(NOT_READ);
    await refreshAll();
    await loadRef();
  };

  const isDemo = Boolean(user?.isDemo || activeOrg?.is_demo) || (user === undefined && !authConfigured);
  const shell = (children) => (
    <div className="w-full min-w-0">
      {isDemo && <DemoSessionBanner user={user?.isDemo ? user : null} busy={action.busy} onPersonaChange={handlePersonaChange} onReset={handleResetDemo} />}
      <PageHeader
        title={t(section.labelKey, section.label)}
        description={t(`${section.labelKey}Summary`, section.summary)}
        actions={orgs?.length > 1 && <Select label={t('workspace.shell.organization')} value={orgId || ''} onChange={(e) => switchOrg(e.target.value)} options={orgs.map((o) => [o.id, o.name])} />}
      />
      <div className="mb-5 empty:hidden"><Notice error={action.error || (loadError && !unread && errorText(loadError))} message={action.message} /></div>
      {pendingInvite && (
        <aside aria-label={t('workspace.shell.inviteLabel')} className="mb-5 flex flex-wrap items-center justify-between gap-3 border-l-2 border-status-success bg-status-success/10 px-4 py-3 text-ui">
          <span className="font-medium text-fg-primary">{t('workspace.shell.inviteBody')}</span>
          <div className="flex items-center gap-2">
            <Button size="sm" onClick={handleConfirmInvite} disabled={action.busy}>{t('workspace.shell.inviteAccept')}</Button>
            <Button size="sm" variant="ghost" onClick={handleDismissInvite} disabled={action.busy}>{t('workspace.shell.inviteDismiss')}</Button>
          </div>
        </aside>
      )}
      {/* One element from the first paint on: drawn again by the panel, the same sentence would appear a second time two seconds later. */}
      {NOTE_ABOVE[section.panel] && <CapabilityStatus id={NOTE_ABOVE[section.panel]} withNote className="mb-5" />}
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
      setBootstrapError(e ? errorText(e) : i18n.t('workspace.shell.startFailed'));
    }
  };

  if (user === undefined) {
    return shell(<SectionOpening section={section} label={t('workspace.shell.opening')} isDemo={isDemo} />);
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
          <label className="flex items-center gap-2 text-ui text-fg-secondary"><input type="checkbox" name="is_demo" /> {t('workspace.shell.createDemo')}</label>
          <Button type="submit" disabled={action.busy}>{t('workspace.shell.create')}</Button>
        </form>
      </Panel>,
    );
  }

  const org = orgs?.find((o) => o.id === orgId);
  if (unread) return shell(<Failure error={unread} onRetry={retry} />);
  if (!org) return shell(<SectionOpening section={section} label={t('workspace.shell.openingOrgs')} isDemo={isDemo} />);
  const isDemoWorkspace = Boolean(user?.isDemo || org.is_demo);
  // Filters handed over in the URL, e.g. the review queue's ?status=SUBMITTED.
  const initialFilters = { status: searchParams.get('status') || '', facility: searchParams.get('facility') || '', period: searchParams.get('period') || '' };

  return shell(
    <div key={orgId + section.id + sectionQuery} className="min-w-0" data-workspace-section={section.id}>
      {/* Panels pick their default period when they mount, so mount them only once periods and facilities have
          loaded (a deep link can arrive before they have). */}
      {!refReady || elsewhere ? <SectionOpening section={section} label={t('workspace.loadingData')} isDemo={isDemo} /> : (
        <WorkspaceSection
          section={section}
          org={org}
          me={me}
          perms={activePerms}
          refData={ref}
          isDemoWorkspace={isDemoWorkspace}
          initialFilters={initialFilters}
          onPeriodsChanged={loadRef}
          onSignOut={signOut}
        />
      )}
    </div>,
  );
}

export function EsgCallback() {
  const router = useRouter();
  const [error, setError] = useState(null);
  useEffect(() => {
    completeSignIn().then(() => router.replace('/platform/esg'), (e) => setError(e.code ? errorText(e) : i18n.t('workspace.errors.signInFailed', { message: e.message })));
  }, [router]);
  return (
    <div className="max-w-prose pt-10">{error ? <Notice error={error} /> : <LoadingState label={i18n.t('workspace.errors.signingIn')} />}</div>
  );
}
