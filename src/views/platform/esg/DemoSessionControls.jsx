import { Tabs } from '../../../components/ui/Tabs';
import { Button, Notice, Panel } from './ui';

export function DisconnectedWorkspacePanel({
  sessionExpired,
  bootstrapError,
  isOfflineDemoAllowed,
  authConfigured,
  onStartFreshDemo,
  onLaunchOfflineDemo,
  onSignIn,
}) {
  return (
    <Panel
      title={sessionExpired ? 'Demo session expired' : 'ESG Workspace Offline'}
      description={
        sessionExpired
          ? 'Your previous demo session expired or the token was rejected.'
          : 'No active ESG workspace session is loaded.'
      }
    >
      {bootstrapError ? (
        <Notice error={bootstrapError} />
      ) : process.env.NEXT_PUBLIC_FASTAPI_API_URL ? (
        <p className="text-sm text-amber-800 dark:text-amber-300">
          The remote API server ({process.env.NEXT_PUBLIC_FASTAPI_API_URL}) is signed out, cold-starting, or unreachable.
        </p>
      ) : (
        <p className="text-sm text-amber-800 dark:text-amber-300">
          No ESG API backend URL is configured (NEXT_PUBLIC_FASTAPI_API_URL is unset) and no active session is loaded.
        </p>
      )}
      <p className="mt-2 text-xs text-fg-secondary">
        No customer or fabricated data is shown while disconnected. Retry the live backend
        {isOfflineDemoAllowed ? ', launch an isolated client-side demo workspace (sample data only; authoritative exports watermarked/disabled)' : ''}
        {authConfigured ? ', or sign in with SSO' : ''}.
      </p>
      <div className="mt-4 flex flex-wrap gap-3">
        <Button onClick={onStartFreshDemo}>
          {sessionExpired ? 'Start fresh demo session' : 'Retry remote connection'}
        </Button>
        {isOfflineDemoAllowed && (
          <Button variant="secondary" onClick={onLaunchOfflineDemo}>
            Launch Isolated Demo Workspace
          </Button>
        )}
        {authConfigured && (
          <Button variant="secondary" onClick={onSignIn}>
            Sign in with SSO
          </Button>
        )}
      </div>
    </Panel>
  );
}

export const ESG_PERMS = {
  org_owner: ['read', 'write', 'review', 'admin'],
  esg_admin: ['read', 'write', 'review', 'admin'],
  data_contributor: ['read', 'write'],
  facility_manager: ['read', 'write'],
  auditor: ['read', 'review'],
  executive_viewer: ['read'],
  supplier_collaborator: [],
};

export function buildEsgTabGroups(can) {
  return [
    {
      id: 'overview-intake',
      label: 'Overview & Intake',
      tabs: [
        { id: 'overview', label: 'Overview' },
        { id: 'bills', label: 'Bill Intake & Analysis' },
        { id: 'setup', label: 'Setup' },
      ],
    },
    {
      id: 'accounting-factors',
      label: 'Accounting & Factors',
      tabs: [
        { id: 'ledger', label: 'Activity Ledger' },
        { id: 'scope3', label: 'Scope 3 Value Chain' },
        { id: 'factors', label: 'Emission Factors' },
        { id: 'metrics', label: 'E/S/G Metrics' },
        { id: 'reports', label: 'Calculations & Reports' },
        { id: 'compliance', label: 'Boundaries, CBAM & EUDR' },
        { id: 'disclosures', label: 'Disclosures' },
      ],
    },
    {
      id: 'rag-evidence',
      label: 'RAG Evidence AI',
      tabs: [{ id: 'evidence', label: 'Evidence AI & Compare' }],
    },
    ...(can.admin || can.review
      ? [{
        id: 'governance',
        label: 'Governance',
        tabs: [
          ...(can.admin ? [{ id: 'members', label: 'Members' }] : []),
          ...(can.review ? [{ id: 'audit', label: 'Audit trail' }] : []),
        ],
      }]
      : []),
  ];
}

export function DemoSessionBanner({
  user,
  confirmReset,
  busy,
  onPersonaChange,
  onRequestReset,
  onConfirmReset,
  onCancelReset,
}) {
  return (
    <aside aria-label="Demo notice" className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-block rounded bg-amber-500/20 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-amber-800 dark:text-amber-300">
              DEMO WORKSPACE — SAMPLE DATA / NOT ASSURED
            </span>
            <span className="font-mono text-[11px] text-amber-900 dark:text-amber-200/80">
              {user?.isOfflineDemo ? 'Interactive client-side evaluation' : 'Ephemeral zero-friction evaluation'}
            </span>
            {user?.isOfflineDemo && (
              <span className="inline-block rounded bg-emerald-500/20 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                Offline Resilient
              </span>
            )}
          </div>
          <p className="text-fg-secondary">
            Synthetic Bangladesh spinning &amp; manufacturing benchmarks. Tenant isolation and dual-control gates are enforced; demo exports are watermarked as non-assurance sample outputs.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] text-fg-secondary">Dual-control persona:</span>
          <Tabs
            tabs={[
              { id: 'owner', label: 'Submitter (Owner)' },
              { id: 'reviewer', label: 'Auditor (Reviewer)' },
            ]}
            activeTab={user?.activePersona === 'reviewer' ? 'reviewer' : 'owner'}
            onChange={onPersonaChange}
            size="sm"
          />
          {!confirmReset ? (
            <Button variant="secondary" onClick={onRequestReset} disabled={busy}>
              Reset demo data
            </Button>
          ) : (
            <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Confirm demo reset">
              <span className="text-xs font-medium text-amber-800 dark:text-amber-300">Reset demo workspace?</span>
              <Button variant="primary" size="sm" onClick={onConfirmReset} disabled={busy}>
                Confirm reset
              </Button>
              <Button variant="secondary" size="sm" onClick={onCancelReset} disabled={busy}>
                Cancel
              </Button>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
