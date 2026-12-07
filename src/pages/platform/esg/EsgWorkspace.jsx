// ESG workspace: sign-in, organization selection and the accounting workflow tabs.
// Role checks here only hide controls; the API enforces every permission.
import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { esgGet, esgSend, clearEsgSession, hasEsgToken, resetOfflineStore, setEsgSession } from '../../../lib/esgApi';
import {
  authConfigured,
  clearStoredDemoSession,
  completeSignIn,
  createLocalOfflineDemoSession,
  isOfflineDemoAllowed,
  loadSession,
  requestDemoSession,
  resetDemoSession,
  resumeDemo,
  saveDemoSession,
  signIn,
  signOut,
  switchDemoPersona,
} from '../../../lib/esgAuth';
import { Button, Input, Notice, Panel, Select, useAction } from './ui';
import { DemoSessionBanner, DisconnectedWorkspacePanel, ESG_PERMS, buildEsgTabGroups } from './DemoSessionControls';
import OverviewPanel from './OverviewPanel';
import EvidenceAssistantPanel from './EvidenceAssistantPanel';
import SetupPanel from './SetupPanel';
import FactorsPanel from './FactorsPanel';
import LedgerPanel from './LedgerPanel';
import ReportsPanel from './ReportsPanel';
import Scope3Panel from './Scope3Panel';
import ComplianceAndBoundariesPanel from './ComplianceAndBoundariesPanel';
import MetricsPanel from './MetricsPanel';
import DisclosuresPanel from './DisclosuresPanel';
import BillAnalysisPanel from './BillAnalysisPanel';
import { AuditPanel, MembersPanel } from './PeoplePanel';
import { Tabs } from '../../../components/ui/Tabs';
import { PageHeader } from '../../../components/ui/PageHeader';

// [COMMENTED OUT FOR PERSONAL REFERENCE — moved PERMS to DemoSessionControls.jsx]
// const PERMS = { ... };
const ORG_KEY = 'carbonos.esg.org';
const INVITE_KEY = 'carbonos.esg.invite';

function safeStorage(fn) {
  try { return fn(); } catch { return null; }
}

export default function EsgWorkspace() {
  const [user, setUser] = useState(undefined); // undefined = loading, null = signed out / offline
  const [me, setMe] = useState(null);
  const [orgs, setOrgs] = useState(null);
  const [orgId, setOrgId] = useState(null);
  const [tab, setTab] = useState('overview');
  const [ref, setRef] = useState({ types: null, periods: null, facilities: null });
  const action = useAction();

  const [loadError, setLoadError] = useState(null);
  const [bootstrapError, setBootstrapError] = useState(null);
  const [sessionExpired, setSessionExpired] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);

  const handleExpiredSession = useCallback((message) => {
    clearStoredDemoSession();
    clearEsgSession();
    setUser(null);
    setMe(null);
    setOrgs(null);
    setOrgId(null);
    setLoadError(null);
    setSessionExpired(true);
    setBootstrapError(message || 'Your demo session has expired or the token is invalid. Start a fresh demo session to continue.');
  }, []);

  useEffect(() => {
    const onExpired = (ev) => handleExpiredSession(ev?.detail?.message);
    window.addEventListener('carbonos:esg:session-expired', onExpired);
    return () => window.removeEventListener('carbonos:esg:session-expired', onExpired);
  }, [handleExpiredSession]);

  const loadOrgs = useCallback(async () => {
    let list;
    try {
      list = await esgGet('/api/esg/organizations');
    } catch (e) {
      if (e?.status === 401) {
        handleExpiredSession(e.message);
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

  const refreshAll = useCallback(async () => {
    let u = null;
    try {
      u = await loadSession();
      setBootstrapError(null);
      setSessionExpired(false);
    } catch (e) {
      setBootstrapError(e?.message || 'Unable to start ESG session.');
      u = null;
    }
    setUser(u);
    if (!u || !hasEsgToken()) return;
    try {
      setMe(await esgGet('/api/esg/me'));
      await loadOrgs();
    } catch (e) {
      if (e?.status === 401) {
        handleExpiredSession(e.message);
        return;
      }
      setLoadError(e.message);
    }
  }, [handleExpiredSession, loadOrgs]);

  const [pendingInvite, setPendingInvite] = useState(null);

  useEffect(() => {
    const invite = new URLSearchParams(window.location.search).get('invite');
    if (invite) {
      safeStorage(() => sessionStorage.setItem(INVITE_KEY, invite));
      window.history.replaceState(null, '', '/platform/esg');
    }
    (async () => {
      let u = null;
      try {
        u = await loadSession();
        setBootstrapError(null);
        setSessionExpired(false);
      } catch (e) {
        setBootstrapError(e?.message || 'Unable to start ESG session.');
        u = null;
      }
      setUser(u);
      if (!u || !hasEsgToken()) return;
      try {
        setMe(await esgGet('/api/esg/me'));
      } catch (e) {
        if (e?.status === 401) {
          handleExpiredSession(e.message);
          return;
        }
        setLoadError(e.message);
      }
      // Require explicit user confirmation before accepting organization invitations
      const pending = safeStorage(() => sessionStorage.getItem(INVITE_KEY));
      if (pending) {
        setPendingInvite(pending);
      }
      await loadOrgs();
    })();
  }, [handleExpiredSession, loadOrgs]);

  const handleConfirmInvite = async () => {
    if (!pendingInvite) return;
    const token = pendingInvite;
    safeStorage(() => sessionStorage.removeItem(INVITE_KEY));
    setPendingInvite(null);
    await action.run(
      () => esgSend('POST', '/api/esg/invitations/accept', { token }),
      (r) => `You joined ${r.organization_name} as ${r.role}.`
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
  // Refresh shared reference data on every tab change so new facilities/periods appear everywhere.
  useEffect(() => { loadRef(); }, [loadRef, tab]);

  const switchOrg = (id) => {
    setEsgSession({ organizationId: id });
    safeStorage(() => localStorage.setItem(ORG_KEY, id));
    setOrgId(id);
    setTab('overview');
  };

  const createOrg = async (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const org = await action.run(() => esgSend('POST', '/api/esg/organizations', { name: f.get('name'), is_demo: f.get('is_demo') === 'on' }),
      'Organization created. You are its owner.');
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
    await action.run(async () => {
      resetOfflineStore();
      await resetDemoSession();
      await refreshAll();
      await loadRef();
    }, 'Demo workspace successfully reset to initial benchmark state.');
  };

  const shell = (children) => (
    <div className="w-full min-w-0 mx-auto max-w-7xl space-y-4">
      <PageHeader
        title="GHG accounting workspace"
        badge="CarbonOS ESG"
        secondaryActions={
          user ? (
            <div className="flex items-center gap-3 text-sm text-mist">
              <span>{user.name}</span>
              <Button variant="secondary" onClick={signOut}>Sign out</Button>
            </div>
          ) : null
        }
      />
      <Notice error={action.error || loadError} message={action.message} />
      {pendingInvite && (
        <aside aria-label="Pending organization invitation" className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
          <span className="text-fg-primary font-medium">
            You have a pending organization invitation link. Accept to join the organization?
          </span>
          <div className="flex items-center gap-2">
            <Button size="sm" onClick={handleConfirmInvite} disabled={action.busy}>Accept Invitation</Button>
            <Button size="sm" variant="secondary" onClick={handleDismissInvite} disabled={action.busy}>Dismiss</Button>
          </div>
        </aside>
      )}
      {children}
    </div>
  );

  const handleStartFreshDemo = async () => {
    resumeDemo();
    clearStoredDemoSession();
    setSessionExpired(false);
    setBootstrapError(null);
    setLoadError(null);
    try {
      await requestDemoSession();
      await refreshAll();
    } catch (e) {
      setBootstrapError(e?.message || 'Unable to start a fresh demo session.');
    }
  };

  if (user === undefined) return shell(<p role="status" className="text-fg-secondary">Loading workspace…</p>);

  if (!user) {
    return shell(
      <DisconnectedWorkspacePanel
        sessionExpired={sessionExpired}
        bootstrapError={bootstrapError}
        isOfflineDemoAllowed={isOfflineDemoAllowed}
        authConfigured={authConfigured}
        onStartFreshDemo={handleStartFreshDemo}
        onLaunchOfflineDemo={async () => {
          const demo = createLocalOfflineDemoSession();
          if (!demo) return;
          saveDemoSession(demo);
          resumeDemo();
          setSessionExpired(false);
          setBootstrapError(null);
          await refreshAll();
        }}
        onSignIn={signIn}
      />,
    );
  }

  if (orgs && orgs.length === 0) {
    return shell(
      <Panel title="Create your organization" description="You become its owner and can invite colleagues afterwards.">
        <form onSubmit={createOrg} className="grid gap-3 sm:grid-cols-[1fr_auto_auto] sm:items-end">
          <Input label="Organization name" name="name" required maxLength={200} />
          <label className="flex items-center gap-2 text-sm text-mist"><input type="checkbox" name="is_demo" /> Demo workspace (sample data only)</label>
          <Button type="submit" disabled={action.busy}>Create organization</Button>
        </form>
      </Panel>,
    );
  }

  const org = orgs?.find((o) => o.id === orgId);
  if (!org) return shell(<p role="status" className="text-mist">Loading organizations…</p>);
  const perms = ESG_PERMS[org.role] || [];
  const can = { write: perms.includes('write'), review: perms.includes('review'), admin: perms.includes('admin') };
  const tabGroups = buildEsgTabGroups(can);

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
          ? <div className="w-full sm:w-72"><Select label="Organization" value={orgId} onChange={(e) => switchOrg(e.target.value)} options={orgs.map((o) => [o.id, o.name])} /></div>
          : <p className="text-lg text-fg-primary">{org.name}</p>}
        <span className="rounded bg-bg-muted px-2 py-1 font-mono text-[11px] text-fg-secondary">Role: {org.role}</span>
        {org.is_demo && !user?.isDemo && (
          <span className="rounded bg-amber-500/20 px-2 py-1 font-mono text-[11px] text-amber-800 dark:text-amber-300">DEMO WORKSPACE — NOT PRODUCTION DATA</span>
        )}
      </div>

      <nav aria-label="ESG workspace sections" data-internal-nav="true" className="w-full">
        <Tabs
          groups={tabGroups}
          activeTab={tab}
          onChange={setTab}
        />
      </nav>
      <div key={orgId + tab} className="min-w-0">
        {tab === 'overview' && (
          <OverviewPanel
            periods={ref.periods}
            facilities={ref.facilities}
            onNavigateTab={setTab}
            isDemoWorkspace={Boolean(user?.isDemo || org.is_demo)}
          />
        )}
        {tab === 'setup' && <SetupPanel canAdmin={can.admin} />}
        {tab === 'factors' && <FactorsPanel canAdmin={can.admin} me={me?.sub} types={ref.types} />}
        {tab === 'ledger' && <LedgerPanel me={me?.sub} can={can} types={ref.types} periods={ref.periods} facilities={ref.facilities} />}
        {tab === 'scope3' && <Scope3Panel me={me?.sub} can={can} periods={ref.periods} facilities={ref.facilities} />}
        {tab === 'reports' && <ReportsPanel me={me?.sub} can={can} periods={ref.periods} facilities={ref.facilities} onPeriodsChanged={loadRef} />}
        {tab === 'compliance' && <ComplianceAndBoundariesPanel can={can} periods={ref.periods} facilities={ref.facilities} />}
        {tab === 'metrics' && <MetricsPanel me={me?.sub} can={can} periods={ref.periods} facilities={ref.facilities} />}
        {tab === 'bills' && (
          <BillAnalysisPanel
            facilities={ref.facilities}
            periods={ref.periods}
            isDemoWorkspace={Boolean(user?.isDemo || org.is_demo)}
          />
        )}
        {tab === 'disclosures' && <DisclosuresPanel me={me?.sub} can={can} periods={ref.periods} />}
        {tab === 'evidence' && (
          <EvidenceAssistantPanel
            canWrite={can.write}
            isDemoWorkspace={Boolean(user?.isDemo || org.is_demo)}
          />
        )}
        {tab === 'members' && <MembersPanel />}
        {tab === 'audit' && <AuditPanel />}
      </div>
    </>,
  );
}

export function EsgCallback() {
  const navigate = useNavigate();
  const [error, setError] = useState(null);
  useEffect(() => {
    completeSignIn().then(() => navigate('/platform/esg', { replace: true }), (e) => setError(e.message));
  }, [navigate]);
  return (
    <div className="mx-auto max-w-xl px-4 pt-16">
      {error ? <p role="alert" className="text-red-700 dark:text-red-300">Sign-in failed: {error}</p> : <p role="status" className="text-fg-secondary">Completing sign-in…</p>}
    </div>
  );
}
