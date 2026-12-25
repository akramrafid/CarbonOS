'use client';

// Renders the active workspace section for the signed-in role. Sections the role cannot use show an explanation
// instead of the panel; the API still rejects any request the role is not allowed to make.
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { canOpenSection, sectionHref } from '../../../config/workspaceSections';
import { CapabilityStatus } from '../../../components/ui/CapabilityStatus';
import { LoadingState } from '../../../components/ui/States';
import EarlyView from './monitoring/views';
import { Panel } from './ui';

// Each section is its own chunk, so a section URL loads only the panel it shows instead of all thirteen (Phase 03-R:
// the workspace's mobile LCP waits on every byte of JavaScript fetched before the session can render).
function SectionLoading() {
  const { t } = useTranslation();
  return <p role="status" className="text-ui text-fg-secondary">{t('workspace.loadingData', 'Loading workspace data…')}</p>;
}
const loading = SectionLoading;
// `opening` renders what the panel can show before the session (its `Opening`, if it has one). It also makes the server
// name the section's script in the page, so that is downloaded with the others and not after the session.
const panel = (module) => ({ default: ({ opening, ...props }) => (opening ? module.Opening && <module.Opening {...props} /> : <module.default {...props} />) });
// Without a loading text there is no Suspense boundary around it, so the server sends the overview's layout in its place in the
// page instead of behind a placeholder.
const CommandCenter = dynamic(() => import('./command-center/CommandCenter').then(panel));
const EvidenceAssistantPanel = dynamic(() => import('./EvidenceAssistantPanel').then(panel), { loading });
const SetupPanel = dynamic(() => import('./SetupPanel').then(panel), { loading });
const FactorsPanel = dynamic(() => import('./FactorsPanel').then(panel), { loading });
const LedgerPanel = dynamic(() => import('./LedgerPanel').then(panel), { loading });
const ReportsPanel = dynamic(() => import('./ReportsPanel').then(panel), { loading });
const Scope3Panel = dynamic(() => import('./Scope3Panel').then(panel), { loading });
const ComplianceAndBoundariesPanel = dynamic(() => import('./ComplianceAndBoundariesPanel').then(panel), { loading });
const MetricsPanel = dynamic(() => import('./MetricsPanel').then(panel), { loading });
const BillAnalysisPanel = dynamic(() => import('./BillAnalysisPanel').then(panel), { loading });
const ClimatePanel = dynamic(() => import('./climate/ClimatePanel').then(panel), { loading });
const StudioPanel = dynamic(() => import('./studio/StudioPanel').then(panel), { loading });
const ObservatoryPanel = dynamic(() => import('./observatory/ObservatoryPanel').then(panel), { loading });
const MonitoringPanel = dynamic(() => import('./monitoring/MonitoringPanel').then(panel), { loading });
const CarbonPanel = dynamic(() => import('./carbon/CarbonPanel').then(panel), { loading });
const SettingsPanel = dynamic(() => import('./SettingsPanel').then(panel), { loading });
const AuditPanel = dynamic(() => import('./AuditPanel').then(panel), { loading });
const MembersPanel = dynamic(() => import('./MembersPanel').then(panel), { loading });

const PANELS = { overview: CommandCenter, setup: SetupPanel, factors: FactorsPanel, ledger: LedgerPanel, reports: ReportsPanel, scope3: Scope3Panel, compliance: ComplianceAndBoundariesPanel, metrics: MetricsPanel, climate: ClimatePanel, studio: StudioPanel, observatory: ObservatoryPanel, monitoring: MonitoringPanel, carbon: CarbonPanel, copilot: EvidenceAssistantPanel, bills: BillAnalysisPanel, settings: SettingsPanel, audit: AuditPanel, members: MembersPanel };

// The introduction of a section does not depend on its data, so it is in the page from the start.
const INTRODUCTION = { compliance: 'disclosurePage.description', scope3: 's3.description', audit: 'auditPage.description', members: 'teamPage.membersDescription', bills: 'evidence.registerDescription', copilot: 'copilot.readOnly' };

/** A section while the session, periods and facilities are on their way. */
export function SectionOpening({ section, label, isDemo }) {
  const { t } = useTranslation();
  const Section = PANELS[section.panel];
  return (
    <>
      {INTRODUCTION[section.panel] && <p className="mb-5 max-w-prose text-ui text-fg-secondary">{t(`workspace.${INTRODUCTION[section.panel]}`)}</p>}
      {['climate', 'studio', 'observatory', 'monitoring', 'carbon'].includes(section.panel) && <CapabilityStatus id={section.capability} withNote className="mb-5" />}
      {section.panel !== 'overview' && <LoadingState label={label} rows={6} />}
      {Section && <Section opening isDemo={isDemo} />}
      {section.panel === 'monitoring' && <EarlyView />}
    </>
  );
}

export default function WorkspaceSection({ section, org, me, perms, refData, isDemoWorkspace, initialFilters, onPeriodsChanged, onSignOut }) {
  const { t } = useTranslation();
  const can = { operate: perms.includes('operate'), facilityOnly: perms.includes('facility_only'), write: perms.includes('write'), review: perms.includes('review'), admin: perms.includes('admin'), lock: perms.includes('lock') };
  const { periods, facilities, types } = refData;

  if (!canOpenSection(section, perms)) {
    return (
      <Panel title={t('workspace.denied.title', 'Not available for your role')}>
        <p className="text-ui text-fg-secondary">
          {can.facilityOnly && !section.facility ? t('workspace.denied.facility') : t('workspace.denied.body', { permission: t(`workspace.settings.perm.${section.requires}`) })}
        </p>
        <Link href={sectionHref('settings')} className="inline-flex min-h-[44px] items-center text-ui font-semibold text-accent underline underline-offset-2">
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
      return <ComplianceAndBoundariesPanel me={me?.sub} can={can} periods={periods} facilities={facilities} types={types?.inventory || []} isDemo={isDemoWorkspace} />;
    case 'metrics':
      return <MetricsPanel me={me?.sub} can={can} periods={periods} facilities={facilities} />;
    case 'bills':
      return <BillAnalysisPanel facilities={facilities} periods={periods} isDemoWorkspace={isDemoWorkspace} canWrite={can.write} canReview={can.review} />;
    case 'climate':
      return <ClimatePanel me={me?.sub} can={can} facilities={facilities} types={types} />;
    case 'studio':
      return <StudioPanel me={me?.sub} can={can} />;
    case 'observatory':
      return <ObservatoryPanel me={me?.sub} can={can} org={org} />;
    case 'monitoring':
      return <MonitoringPanel me={me?.sub} can={can} isDemo={isDemoWorkspace} />;
    case 'carbon':
      return <CarbonPanel me={me?.sub} can={can} isDemo={isDemoWorkspace} facilities={facilities} />;
    case 'copilot':
      return <EvidenceAssistantPanel canWrite={can.write} isDemoWorkspace={isDemoWorkspace} />;
    case 'members':
      return <MembersPanel me={me?.sub} facilities={facilities} />;
    case 'audit':
      return <AuditPanel />;
    case 'settings':
      return <SettingsPanel me={me} org={org} permissions={perms} facilities={facilities} isDemo={isDemoWorkspace} onSignOut={onSignOut} />;
    default:
      return null;
  }
}
