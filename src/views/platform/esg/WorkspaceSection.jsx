'use client';

// Renders the active workspace section for the signed-in role. Sections the role cannot use show an explanation
// instead of the panel; the API still rejects any request the role is not allowed to make.
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { canOpenSection, sectionHref } from '../../../config/workspaceSections';
import { Panel } from './ui';
import CommandCenter from './command-center/CommandCenter';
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
import SettingsPanel from './SettingsPanel';
import { AuditPanel, MembersPanel } from './PeoplePanel';

export default function WorkspaceSection({ section, org, me, perms, refData, isDemoWorkspace, initialFilters, onPeriodsChanged, onSignOut }) {
  const { t } = useTranslation();
  const can = { write: perms.includes('write'), review: perms.includes('review'), admin: perms.includes('admin') };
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
      return <ReportsPanel me={me?.sub} can={can} periods={periods} facilities={facilities} onPeriodsChanged={onPeriodsChanged} />;
    case 'compliance':
      return (
        <div className="space-y-6">
          <DisclosuresPanel me={me?.sub} can={can} periods={periods} />
          <ComplianceAndBoundariesPanel can={can} periods={periods} facilities={facilities} />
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
