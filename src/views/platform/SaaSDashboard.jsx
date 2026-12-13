'use client';

import React, { Suspense, lazy } from 'react';
import Link from 'next/link';
import {
  Grid,
  Compass,
  CheckCircle2,
  CheckCircle,
  Calendar as CalendarIcon,
  BarChart2,
  Users,
  Settings,
  HelpCircle,
  Database,
  FileText,
  Sliders,
  Layers,
  Building
} from '@/components/ui/icons';
import { PageHeader } from '../../components/ui/PageHeader';
import { Tabs } from '../../components/ui/Tabs';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';

// State hook
import { useSaaSDashboardState } from '../../features/saas/useSaaSDashboardState';

// Default initial tab imported eagerly so /platform/saas-dashboard hydrates without a Suspense flash
import ExecutiveOverviewPanel from '../../features/saas/components/ExecutiveOverviewPanel';
// Lazy-loaded secondary Feature Panels
const MaterialityPanel = lazy(() => import('../../features/saas/components/MaterialityPanel'));
const TasksPanel = lazy(() => import('../../features/saas/components/TasksPanel'));
const EsgCalendarPanel = lazy(() => import('../../features/saas/components/EsgCalendarPanel'));
const EsgAnalyticsPanel = lazy(() => import('../../features/saas/components/EsgAnalyticsPanel'));
const EsgTeamPanel = lazy(() => import('../../features/saas/components/EsgTeamPanel'));
const EsgSettingsPanel = lazy(() => import('../../features/saas/components/EsgSettingsPanel'));
const EsgHelpPanel = lazy(() => import('../../features/saas/components/EsgHelpPanel'));

// Lazy-loaded Core Studios & Modals
const DuckDBEngineView = lazy(() => import('./components/DuckDBEngineView').then(m => ({ default: m.DuckDBEngineView })));
const SatelliteMRVStudio = lazy(() => import('./components/SatelliteMRVStudio').then(m => ({ default: m.SatelliteMRVStudio })));
const FactorRegistryStudio = lazy(() => import('./components/FactorRegistryStudio').then(m => ({ default: m.FactorRegistryStudio })));
const AtlasBenchmarkStudio = lazy(() => import('./components/AtlasBenchmarkStudio').then(m => ({ default: m.AtlasBenchmarkStudio })));
const ConglomerateTreeStudio = lazy(() => import('./components/ConglomerateTreeStudio').then(m => ({ default: m.ConglomerateTreeStudio })));
const UniversalUtilityExtractor = lazy(() => import('./components/UniversalUtilityExtractor').then(m => ({ default: m.UniversalUtilityExtractor })));
const ActivityEvidenceWorkspace = lazy(() => import('./components/ActivityEvidenceWorkspace').then(m => ({ default: m.ActivityEvidenceWorkspace })));
const EsgReportGenerator = lazy(() => import('./components/EsgReportGenerator').then(m => ({ default: m.EsgReportGenerator })));
const VerificationReadinessCenter = lazy(() => import('./components/VerificationReadinessCenter').then(m => ({ default: m.VerificationReadinessCenter })));
const EsgAuditModal = lazy(() => import('./components/EsgAuditModal').then(m => ({ default: m.EsgAuditModal })));
const CorporateClientModal = lazy(() => import('../../features/saas/components/CorporateClientModal'));
const AddProjectModal = lazy(() => import('../../features/saas/components/AddProjectModal'));
const AddMemberModal = lazy(() => import('../../features/saas/components/AddMemberModal'));

const PanelFallback = () => (
    <div className="w-full min-h-[360px] rounded-2xl border border-border-subtle bg-bg-surface/80 flex items-center justify-center text-sm font-mono text-fg-muted animate-pulse">
      Loading workspace panel...
    </div>
    );

export const SaaSDashboard = () => {
  const [retiredInsets, setRetiredInsets] = React.useState(250);
  const [hydrated, setHydrated] = React.useState(false);
  React.useEffect(() => { setHydrated(true); }, []);
    const state = useSaaSDashboardState();
    const {
      isLight,
      activeMenu,
      setActiveMenu,
      lang,
      locale,
      currency,
      activeClient,
      setIsClientModalOpen,
      isClientModalOpen,
      isEsgAuditModalOpen,
      setIsEsgAuditModalOpen,
      esgMetrics,
      results,
      inputs,
      ef,
      calculateEmissions,
      setCustomItems,
      showToast,
      // toast,
      openTasksCount,
      isAddProjectOpen,
      setIsAddProjectOpen,
      newProject,
      setNewProject,
      handleAddProject,
      isAddMemberOpen,
      setIsAddMemberOpen,
      newMember,
      setNewMember,
      handleAddMember,
      handleSelectClient
    } = state;

    const tabGroups = [
    {
      id: 'overview-governance',
    label: lang === 'bn' ? 'ওভারভিউ ও গভর্ন্যান্স' : 'Overview & Governance',
    icon: <Grid className="w-4 h-4" />,
    tabs: [
    {id: 'Dashboard', label: lang === 'bn' ? 'ড্যাশবোর্ড' : 'Dashboard', icon: <Grid className="w-4 h-4" /> },
    {id: 'Materiality', label: lang === 'bn' ? 'ম্যাটেরিয়ালিটি' : 'Materiality', icon: <Compass className="w-4 h-4" /> },
    {
      id: 'Audit & Compliance',
    label: lang === 'bn' ? 'অডিট ও কমপ্লায়েন্স' : 'Audit & Compliance',
    icon: <CheckCircle2 className="w-4 h-4" />,
    badge: <Badge variant="emerald" size="sm">ISO 14064</Badge>
        },
    {
      id: 'Tasks',
    label: lang === 'bn' ? 'টাস্ক' : 'Tasks',
    icon: <CheckCircle className="w-4 h-4" />,
          badge: openTasksCount > 0 ? <Badge variant="warning" size="sm">{openTasksCount}</Badge> : undefined
        },
    {id: 'Calendar', label: lang === 'bn' ? 'ক্যালেন্ডার' : 'Calendar', icon: <CalendarIcon className="w-4 h-4" /> },
    {id: 'Team', label: lang === 'bn' ? 'টিম' : 'Team', icon: <Users className="w-4 h-4" /> },
    {id: 'Settings', label: lang === 'bn' ? 'সেটিংস' : 'Settings', icon: <Settings className="w-4 h-4" /> },
    {id: 'Help', label: lang === 'bn' ? 'সাহায্য' : 'Help', icon: <HelpCircle className="w-4 h-4" /> }
    ]
    },
    {
      id: 'data-evidence',
    label: lang === 'bn' ? 'ডেটা ও প্রমাণ' : 'Data & Evidence',
    icon: <FileText className="w-4 h-4" />,
    tabs: [
    {id: 'Utility Invoices', label: 'Utility Invoices', icon: <FileText className="w-4 h-4" /> },
    {id: 'Activity & Evidence', label: 'Evidence', icon: <FileText className="w-4 h-4" /> },
    {id: 'ESG Reports', label: 'Reports', icon: <FileText className="w-4 h-4" /> },
    {id: 'Analytics', label: lang === 'bn' ? 'অ্যানালিটিক্স' : 'Analytics', icon: <BarChart2 className="w-4 h-4" /> }
    ]
    },
    {
      id: 'advanced-studios',
    label: lang === 'bn' ? 'অ্যাডভান্সড স্টুডিও' : 'Advanced Studios',
    icon: <Layers className="w-4 h-4" />,
    tabs: [
    {id: 'DuckDB Engine', label: 'DuckDB Engine', icon: <Database className="w-4 h-4" /> },
    {id: 'Satellite MRV', label: 'Satellite MRV', icon: <Sliders className="w-4 h-4" /> },
    {id: 'Factor Registry', label: 'Factor Registry', icon: <Layers className="w-4 h-4" /> },
    {id: 'ATLAS Benchmark', label: 'ATLAS Benchmark', icon: <BarChart2 className="w-4 h-4" /> },
    {id: 'Entity Tree', label: 'Entity Tree', icon: <Building className="w-4 h-4" /> }
    ]
    }
    ];

    return (
      <div
        className="w-full max-w-[1600px] mx-auto flex flex-col space-y-4"
        data-hydrated={hydrated ? 'true' : undefined}
      >
        {/* [COMMENTED OUT FOR PERSONAL REFERENCE — replaced local fixed toast box with ToastContext]
      {toast.show && (
        <div role="status" aria-live="polite" className="fixed bottom-6 right-6 z-[100] ...">
          <span>{toast.message}</span>
        </div>
      )} */}

        {/* Page Header (Design Principle 1: Exactly 1 H1 per page) */}
        <PageHeader
          title={lang === 'bn' ? "কর্পোরেট ইএসজি ও কার্বন অ্যাকাউন্টিং" : "Corporate ESG & Carbon Accounting"}
          description={
            lang === 'bn'
              ? "জিএইচজি প্রোটোকল কর্পোরেট স্ট্যান্ডার্ড, আইএসও ১৪০৬৪-১ ও ডুয়াল স্কোপ-২ অ্যাকাউন্টিং কনসোল"
              : `GHG Protocol Corporate Standard & ISO 14064-1 workspace for ${activeClient.name}`
          }
          badge={<Badge variant="emerald" dot>{activeClient.name}</Badge>}
          breadcrumbs={[
            { label: 'Platform', path: '/platform/mrv-dashboard' },
            { label: 'ESG Workspace', path: '/platform/saas-dashboard' }
          ]}
          /* [COMMENTED OUT FOR PERSONAL REFERENCE — PageHeader ignored unsupported 'actions' prop; split into secondaryActions + primaryAction] */
          secondaryActions={
            <Button
              variant="secondary"
              size="sm"
              className="min-h-[44px] min-w-[44px]"
              onClick={() => setIsClientModalOpen(true)}
            >
              Switch Client
            </Button>
          }
          primaryAction={
            <Button
              variant="primary"
              size="sm"
              className="min-h-[44px] min-w-[44px]"
              onClick={() => setIsEsgAuditModalOpen(true)}
            >
              24-Capsule Audit
            </Button>
          }
        />

        {/* Persistent Demo Disclosure Banner (Authenticity Register A24) */}
        <aside
          role="note"
          aria-label="Demo dashboard notice"
          className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs flex flex-wrap items-center justify-between gap-3"
        >
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-block rounded bg-amber-500/20 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-amber-800 dark:text-amber-300">
              DEMO DASHBOARD
            </span>
            <span className="text-fg-secondary">
              Illustrative sample metrics only — not customer data and not externally assured. Real GHG accounting records live in the ESG Workspace.
            </span>
          </div>
          <Link
            href="/platform/esg"
            className="font-mono text-xs font-semibold text-accent underline underline-offset-2 shrink-0"
          >
            Open ESG Workspace &rarr;
          </Link>
        </aside>

        {/* Grouped Tabs Navigation */}
        <div className="w-full">
          <Tabs
            groups={tabGroups}
            activeTab={activeMenu}
            onChange={setActiveMenu}
          />
        </div>

        {/* Active Tab Panel */}
        <div className="w-full">
          <Suspense fallback={<PanelFallback />}>
            {activeMenu === 'Dashboard' && <ExecutiveOverviewPanel {...state} />}
            {activeMenu === 'Materiality' && <MaterialityPanel {...state} />}
            {activeMenu === 'Audit & Compliance' && (
              <VerificationReadinessCenter
                activeClientId={state.activeClientId}
                isLight={isLight}
                locale={locale}
                currency={currency}
                showToast={showToast}
              />
            )}
            {activeMenu === 'Tasks' && <TasksPanel {...state} />}
            {activeMenu === 'Calendar' && <EsgCalendarPanel {...state} />}
            {activeMenu === 'Analytics' && <EsgAnalyticsPanel {...state} />}
            {activeMenu === 'Team' && <EsgTeamPanel {...state} />}
            {activeMenu === 'Settings' && <EsgSettingsPanel {...state} />}
            {activeMenu === 'Help' && <EsgHelpPanel {...state} />}

            {/* Studios */}
            {activeMenu === 'DuckDB Engine' && (
              <DuckDBEngineView
                isLight={isLight}
                locale={locale}
                currency={currency}
                activityInputs={inputs}
                activityResults={results}
                onRecalculate={() => calculateEmissions(inputs, ef)}
              />
            )}
            {activeMenu === 'Satellite MRV' && (
              <SatelliteMRVStudio
                isLight={isLight}
                locale={locale}
                grossEmissions={Number(results?.total) || 1667.64}
                retiredInsets={retiredInsets}
                onRetireInset={(amt) => {
                  setRetiredInsets((prev) => prev + Number(amt || 0));
                  showToast(`Retired ${amt} tCO₂e demo inset credit.`, 'success');
                }}
              />
            )}
            {activeMenu === 'Factor Registry' && (
              <FactorRegistryStudio isLight={isLight} locale={locale} />
            )}
            {activeMenu === 'ATLAS Benchmark' && (
              <AtlasBenchmarkStudio isLight={isLight} locale={locale} />
            )}
            {activeMenu === 'Entity Tree' && (
              <ConglomerateTreeStudio isLight={isLight} locale={locale} />
            )}
            {activeMenu === 'Utility Invoices' && (
              <UniversalUtilityExtractor
                isLight={isLight}
                locale={locale}
                activeClientId={state.activeClientId}
                onApplyToLedger={(extractedData) => {
                  const segs = Array.isArray(extractedData?.segments) ? extractedData.segments : [];
                  if (segs.length > 0 && typeof setCustomItems === 'function') {
                    const mapped = segs.map((seg, idx) => ({
                      id: `util-${Date.now()}-${idx}`,
                      name: `${seg.name || 'Utility Line Item'} (${extractedData.invoice || 'Invoice'})`,
                      categoryId: seg.scope === 'Scope 1' ? 'fuel' : seg.scope === 'Scope 2' ? 'electricity' : 'other',
                      scope: seg.scope || 'Scope 2',
                      spendBdt: Number(seg.cost_bdt) || 0,
                      quantity: Number(seg.qty) || 0,
                      unit: seg.unit || 'Units',
                      factor: Number(seg.factor) || 0,
                      carbonKg: seg.emissions_t != null ? Math.round(Number(seg.emissions_t) * 1000) : 0
                    }));
                    setCustomItems((prev) => [...prev, ...mapped]);
                    if (typeof calculateEmissions === 'function') {
                      calculateEmissions(inputs, ef);
                    }
                  }
                  showToast(
                    lang === 'bn'
                      ? `ইউটিলিটি লেজার আপডেট সম্পন্ন: ${segs.length} টি সেগমেন্ট অন্তর্ভুক্ত`
                      : `Universal utility ledger updated: ${segs.length} segments applied (${extractedData.audit_seal || 'local session'}).`,
                    "success"
                  );
                }}
              />
            )}
            {activeMenu === 'Activity & Evidence' && (
              <ActivityEvidenceWorkspace
                activeClientId={state.activeClientId}
                isLight={isLight}
                locale={locale}
                currency={currency}
                showToast={showToast}
              />
            )}
            {activeMenu === 'ESG Reports' && (
              <EsgReportGenerator
                activeClientId={state.activeClientId}
                isLight={isLight}
                locale={locale}
                currency={currency}
                showToast={showToast}
              />
            )}
          </Suspense>
        </div>

        {/* Global Modals with Suspense */}
        <Suspense fallback={null}>
          {isEsgAuditModalOpen && (
            <EsgAuditModal
              isOpen={isEsgAuditModalOpen}
              onClose={() => setIsEsgAuditModalOpen(false)}
              isLight={isLight}
              activeClient={activeClient}
              esgMetrics={esgMetrics}
              results={results}
              inputs={inputs}
              ef={ef}
              marketFactor={0.12}
            />
          )}

          {isClientModalOpen && (
            <CorporateClientModal
              isOpen={isClientModalOpen}
              onClose={() => setIsClientModalOpen(false)}
              isLight={isLight}
              activeClientId={state.activeClientId}
              handleSelectClient={handleSelectClient}
            />
          )}

          {isAddProjectOpen && (
            <AddProjectModal
              isOpen={isAddProjectOpen}
              onClose={() => setIsAddProjectOpen(false)}
              newProject={newProject}
              setNewProject={setNewProject}
              handleAddProject={handleAddProject}
            />
          )}

          {isAddMemberOpen && (
            <AddMemberModal
              isOpen={isAddMemberOpen}
              onClose={() => setIsAddMemberOpen(false)}
              newMember={newMember}
              setNewMember={setNewMember}
              handleAddMember={handleAddMember}
            />
          )}
        </Suspense>
      </div>
      );
};

      export default SaaSDashboard;
