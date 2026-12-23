'use client';

// Renders the active workspace section for the signed-in role. Sections the role cannot use show an explanation
// instead of the panel; the API still rejects any request the role is not allowed to make.
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { canOpenSection, sectionHref } from '../../../config/workspaceSections';
import { Panel } from './ui';

// Each section is its own chunk, so a section URL loads only the panel it shows instead of all thirteen (Phase 03-R:
// the workspace's mobile LCP waits on every byte of JavaScript fetched before the session can render).
function SectionLoading() {
  const { t } = useTranslation();
  return <p role="status" className="text-sm text-fg-secondary">{t('workspace.loadingData', 'Loading workspace data…')}</p>;
}
const loading = SectionLoading;
const CommandCenter = dynamic(() => import('./command-center/CommandCenter'), { loading });
const EvidenceAssistantPanel = dynamic(() => import('./EvidenceAssistantPanel'), { loading });
const SetupPanel = dynamic(() => import('./SetupPanel'), { loading });
const FactorsPanel = dynamic(() => import('./FactorsPanel'), { loading });
const LedgerPanel = dynamic(() => import('./LedgerPanel'), { loading });
const ReportsPanel = dynamic(() => import('./ReportsPanel'), { loading });
const Scope3Panel = dynamic(() => import('./Scope3Panel'), { loading });
const ComplianceAndBoundariesPanel = dynamic(() => import('./ComplianceAndBoundariesPanel'), { loading });
const MetricsPanel = dynamic(() => import('./MetricsPanel'), { loading });
const DisclosuresPanel = dynamic(() => import('./DisclosuresPanel'), { loading });
const BillAnalysisPanel = dynamic(() => import('./BillAnalysisPanel'), { loading });
const SettingsPanel = dynamic(() => import('./SettingsPanel'), { loading });
const AuditPanel = dynamic(() => import('./PeoplePanel').then((m) => m.AuditPanel), { loading });
const MembersPanel = dynamic(() => import('./PeoplePanel').then((m) => m.MembersPanel), { loading });

export default function WorkspaceSection({ section, org, me, perms, refData, isDemoWorkspace, initialFilters, onPeriodsChanged, onSignOut }) {
  const { t } = useTranslation();
  const can = { write: perms.includes('write'), review: perms.includes('review'), admin: perms.includes('admin'), lock: perms.includes('lock') };
  const { periods, facilities, types } = refData;

  if (!canOpenSection(section, perms)) {
    return (
      <Panel title={t('workspace.denied.title', 'Not available for your role')}>
        <p className="text-sm text-fg-secondary">
          {t('workspace.denied.body', {
            permission: section.requires,
            defaultValue: `This section needs the “${section.requires}” permission, which your role does not have. Ask an administrator of this organisation if you need access.`,
          })}
        </p>
        <Link href={sectionHref('settings')} className="inline-flex min-h-[44px] items-center text-sm font-semibold text-accent underline underline-offset-2">
          {t('workspace.denied.seeAccess', 'See what your role allows')}
        </Link>
      </Panel>
    );
  }

  switch (section.panel) {
    case 'overview':
      return <CommandCenter periods={periods} facilities={facilities} isDemoWorkspace={isDemoWorkspace} permissions={perms} />;
    case 'setup':
      return <SetupPanel canAdmin={can.admin} />;
    case 'factors':
      return <FactorsPanel canAdmin={can.admin} me={me?.sub} types={types} />;
    case 'ledger':
      return <LedgerPanel me={me?.sub} can={can} types={types} periods={periods} facilities={facilities} initialFilters={initialFilters} />;
    case 'scope3':
      return <Scope3Panel me={me?.sub} can={can} periods={periods} facilities={facilities} />;
    case 'reports':
      return <ReportsPanel org={org} initialPeriod={initialFilters?.period} me={me?.sub} can={can} periods={periods} facilities={facilities} onPeriodsChanged={onPeriodsChanged} />;
    case 'compliance':
      return (
        <div className="space-y-6">
          <DisclosuresPanel me={me?.sub} can={can} periods={periods} />
          <ComplianceAndBoundariesPanel me={me?.sub} can={can} periods={periods} facilities={facilities} />
        </div>
      );
    case 'metrics':
      return <MetricsPanel me={me?.sub} can={can} periods={periods} facilities={facilities} />;
    case 'bills':
      return <BillAnalysisPanel facilities={facilities} periods={periods} isDemoWorkspace={isDemoWorkspace} canWrite={can.write} canReview={can.review} />;
    case 'copilot':
      return <EvidenceAssistantPanel canWrite={can.write} isDemoWorkspace={isDemoWorkspace} />;
    case 'members':
      return <MembersPanel />;
    case 'audit':
      return <AuditPanel />;
    case 'settings':
      return <SettingsPanel me={me} org={org} permissions={perms} isDemo={isDemoWorkspace} onSignOut={onSignOut} />;
    default:
      return null;
  }
}
