'use client';

import React, { Suspense, lazy } from 'react';
import {
  Activity,
  ShieldCheck,
  Mountain,
  Map as MapIcon,
  Sliders,
  FileText,
  AlertTriangle,
  Settings as SettingsIcon,
  Plane,
  ClipboardList,
  Beaker,
  Flame,
  ListChecks,
  Sun
} from '@/components/ui/icons';
import { PageHeader } from '../../components/ui/PageHeader';
import { Tabs } from '../../components/ui/Tabs';
import { Badge } from '../../components/ui/Badge';
import { DataProvenanceBadge } from '../../components/ui/DataProvenanceBadge';
import { Toast } from '../../components/ui/Toast';
import { API_CONNECTION_STATES } from '../../lib/apiClient';
import { LAYER_CONFIG, PROJECT_PROFILES } from '../../features/carbon-monitoring/constants';
import { useCarbonMonitoringState } from '../../features/carbon-monitoring/useCarbonMonitoringState';
import { DemoWalkthroughBar } from '../../features/carbon-monitoring/components/DemoWalkthroughBar';

// Lazy-loaded Feature Panels
const BiomassOverviewPanel = lazy(() => import('../../features/carbon-monitoring/components/BiomassOverviewPanel'));
const VerraAuditPanel = lazy(() => import('../../features/carbon-monitoring/components/VerraAuditPanel'));
const TieredVerificationPanel = lazy(() => import('../../features/carbon-monitoring/components/TieredVerificationPanel'));
const GisMapPanel = lazy(() => import('../../features/carbon-monitoring/components/GisMapPanel'));
const SatelliteScenePanel = lazy(() => import('../../features/carbon-monitoring/components/SatelliteScenePanel'));
const ReportsPanel = lazy(() => import('../../features/carbon-monitoring/components/ReportsPanel'));
const AlertsPanel = lazy(() => import('../../features/carbon-monitoring/components/AlertsPanel'));
const SettingsPanel = lazy(() => import('../../features/carbon-monitoring/components/SettingsPanel'));
const DmrvMapStudio = lazy(() => import('../../components/DmrvMapStudio'));

// Lazy-loaded 10-Screen Forest Dept Demo Panels
const DroneModulePanel = lazy(() => import('../../features/carbon-monitoring/components/demo/DroneModulePanel'));
const FieldPlotPanel = lazy(() => import('../../features/carbon-monitoring/components/demo/FieldPlotPanel'));
const SoilLabImportPanel = lazy(() => import('../../features/carbon-monitoring/components/demo/SoilLabImportPanel'));
const BiocharModulePanel = lazy(() => import('../../features/carbon-monitoring/components/demo/BiocharModulePanel'));
const ReadinessChecklistPanel = lazy(() => import('../../features/carbon-monitoring/components/demo/ReadinessChecklistPanel'));
const GroupedSolarPanel = lazy(() => import('../../features/carbon-monitoring/components/solar/GroupedSolarPanel'));

const PanelLoadingFallback = () => (
  <div className="w-full min-h-[360px] rounded-2xl border border-border bg-surface/60 flex items-center justify-center text-sm font-mono text-fg-muted animate-pulse">
    Loading panel...
  </div>
);

/**
 * CarbonMonitoring Page
 * Operates strictly in Product Mode with explicit LIVE / SIMULATED / MOCK / ROADMAP provenance badges.
 */
export const CarbonMonitoring = () => {
  const state = useCarbonMonitoringState();
  const {
    isBn,
    activeTab,
    setActiveTab,
    projectType = 'MANGROVE',
    setProjectType,
    verificationTasks = [],
    activeAlerts = [],
    selectedJob = null,
    backendConnectionState,
    dashboardStatus
  } = state;
  // Connected only when the server is up and its carbon endpoints answered: /healthz alone can come from an API that
  // does not serve /api/carbon at all. Reachability is not live data, so these badges say "connected"; LIVE is kept
  // for a run whose pixels the server verified (isLiveEoVerified below).
  const pipelineConnected =
    backendConnectionState === API_CONNECTION_STATES.CONNECTED && dashboardStatus?.state === 'loaded';
  const pipelineBadge = pipelineConnected
    ? <DataProvenanceBadge status="ROADMAP" label={isBn ? 'সার্ভার সংযুক্ত' : 'SERVER CONNECTED'} />
    : <DataProvenanceBadge status="ROADMAP" label={isBn ? 'সংযুক্ত নয়' : 'NOT CONNECTED'} />;

  const activeProfile = PROJECT_PROFILES[projectType] || PROJECT_PROFILES.MANGROVE;
  const isLiveEoVerified = Boolean(
    selectedJob && selectedJob.eo_pixel_verified === true
  );
  const isSimulatedJob = Boolean(selectedJob && !isLiveEoVerified);

  const pendingVerificationCount = verificationTasks.filter(t => t.status === 'pending').length;
  const unresolvedAlertsCount = activeAlerts.filter(a => !a.is_resolved).length;

  const tabGroups = [
    {
      id: 'monitoring-spatial',
      label: isBn ? 'মনিটরিং ও ম্যাপ' : 'Monitoring & Spatial',
      icon: <Activity className="w-4 h-4" />,
      tabs: [
        { id: 'dashboard', label: isBn ? 'ড্যাশবোর্ড' : 'Overview', icon: <Activity className="w-4 h-4" /> },
        {
          id: 'map',
          label: isBn ? 'প্রজেক্ট সেটআপ ও ম্যাপ' : 'Project Setup & Map',
          icon: <MapIcon className="w-4 h-4" />,
          badge: pipelineBadge
        },
        { id: 'dmrv_3d', label: isBn ? '৩ডি স্যাটেলাইট ডিএমআরভি' : '3D Satellite dMRV', icon: <Mountain className="w-4 h-4" /> },
        {
          id: 'satellite',
          label: isBn ? 'স্যাটেলাইট ইঞ্জিন' : 'Satellite Engine',
          icon: <Sliders className="w-4 h-4" />,
          badge: pipelineBadge
        }
      ]
    },
    {
      id: 'field-biochar-demo',
      label: isBn ? 'ড্রোন, ফিল্ড, সয়েল ও বায়োচার' : 'Drone, Field, Soil & Biochar',
      icon: <Beaker className="w-4 h-4" />,
      tabs: [
        {
          id: 'drone_module',
          label: isBn ? 'ড্রোন মডিউল' : 'Drone Module',
          icon: <Plane className="w-4 h-4" />,
          badge: <DataProvenanceBadge status="SIMULATED" />
        },
        {
          id: 'field_plots',
          label: isBn ? 'ফিল্ড প্লট অ্যাপ' : 'Field Plot App',
          icon: <ClipboardList className="w-4 h-4" />,
          badge: <DataProvenanceBadge status="MOCK" />
        },
        {
          id: 'soil_lab',
          label: isBn ? 'সয়েল ল্যাব ইমপোর্ট' : 'Soil Lab Import',
          icon: <Beaker className="w-4 h-4" />,
          badge: <DataProvenanceBadge status="SIMULATED" />
        },
        {
          id: 'biochar_module',
          label: isBn ? 'বায়োচার ট্রেসেবিলিটি' : 'Biochar',
          icon: <Flame className="w-4 h-4" />,
          badge: <DataProvenanceBadge status="MOCK" />
        },
        {
          id: 'grouped_solar',
          label: isBn ? 'গ্রুপড সোলার (AMS-I.D)' : 'Grouped Solar',
          icon: <Sun className="w-4 h-4" />,
          badge: <DataProvenanceBadge status="MOCK" />
        }
      ]
    },
    {
      id: 'verification-compliance',
      label: isBn ? 'ভেরিফিকেশন ও কমপ্লায়েন্স' : 'Verification & Compliance',
      icon: <ShieldCheck className="w-4 h-4" />,
      tabs: [
        {
          id: 'verra_audit',
          label: isBn ? 'কার্বন ইঞ্জিন ও অডিট' : 'Carbon Engine & Audit',
          icon: <ShieldCheck className="w-4 h-4" />,
          badge: <DataProvenanceBadge status={isLiveEoVerified ? 'LIVE' : 'SIMULATED'} />
        },
        {
          id: 'tiered_verification',
          label: isBn ? 'এআই ও কিউএ প্যানেল' : 'AI & QA Panel',
          icon: <Mountain className="w-4 h-4" />,
          badge: pendingVerificationCount > 0 ? <Badge variant="warning" size="sm">{pendingVerificationCount}</Badge> : <DataProvenanceBadge status="MOCK" />
        },
        {
          id: 'reports',
          label: isBn ? 'অডিট ট্রেইল ও রিপোর্ট' : 'Audit Trail & Export',
          icon: <FileText className="w-4 h-4" />,
          badge: <DataProvenanceBadge status="ROADMAP" />
        },
        {
          id: 'readiness_checklist',
          label: isBn ? 'প্রস্তুতি চেকলিস্ট' : 'Readiness Checklist',
          icon: <ListChecks className="w-4 h-4" />
        }
      ]
    },
    {
      id: 'operations',
      label: isBn ? 'অপারেশনস' : 'Operations',
      icon: <AlertTriangle className="w-4 h-4" />,
      tabs: [
        {
          id: 'alerts',
          label: isBn ? 'ঝুঁকি অ্যালার্ট' : 'Alerts',
          icon: <AlertTriangle className="w-4 h-4" />,
          badge: unresolvedAlertsCount > 0 ? <Badge variant="danger" size="sm">{unresolvedAlertsCount}</Badge> : undefined
        },
        { id: 'settings', label: isBn ? 'সেটিংস' : 'Settings', icon: <SettingsIcon className="w-4 h-4" /> }
      ]
    }
  ];

  return (
    <div className="w-full max-w-[1780px] mx-auto flex flex-col space-y-4">
      {/* Page Header (Design Principle 1: Exactly 1 H1 per page) */}
      {state.toast.show && (
        <Toast message={state.toast.message} type={state.toast.type} onClose={() => state.setToast({ show: false, message: '', type: 'success' })} />
      )}
      <PageHeader
        title={isBn ? 'জিআইএস রিমোট সেন্সিং ও ডিজিটাল এমআরভি' : 'GIS Remote Sensing & Digital MRV'}
        description={
          isBn
            ? `${activeProfile.nameBn} — ${activeProfile.methodologyCode} · ডেমো বা খসড়া অনুমান, ভিভিবি যাচাই সাপেক্ষে`
            : `${activeProfile.nameEn} (${activeProfile.methodologyCode}) — Draft estimates pending VVB validation & verification`
        }
        badge={
          isLiveEoVerified ? (
            <DataProvenanceBadge status="LIVE" label="LIVE EO (Pending VVB)" />
          ) : isSimulatedJob ? (
            <DataProvenanceBadge status="SIMULATED" label="SIMULATED / ILLUSTRATIVE DATA" />
          ) : pipelineConnected ? (
            <DataProvenanceBadge status="ROADMAP" label={isBn ? 'সার্ভার সংযুক্ত · এখনো কোনো বিশ্লেষণ নেই' : 'Analysis server connected · no run yet'} />
          ) : (
            <DataProvenanceBadge status="ROADMAP" label={isBn ? 'বিশ্লেষণ সার্ভার সংযুক্ত নয়' : 'Analysis server not connected'} />
          )
        }
        breadcrumbs={[
          { label: 'Platform', path: '/platform/mrv-dashboard' },
          { label: 'Digital MRV Studio', path: '/carbon-monitoring' }
        ]}
      />

      {/* Unified ARR / Mangrove / Biochar Project-Type Switch & 10-Screen Demo Guide */}
      <DemoWalkthroughBar
        isBn={isBn}
        projectType={projectType}
        setProjectType={setProjectType}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        isLiveEoVerified={isLiveEoVerified}
      />

      {/* Grouped Tabs Navigation */}
      <div className="w-full">
        <Tabs
          groups={tabGroups}
          activeTab={activeTab}
          onChange={setActiveTab}
        />
      </div>

      {/* Active Tab Panel with Suspense Lazy Loading */}
      <div className="w-full">
        <Suspense fallback={<PanelLoadingFallback />}>
          {activeTab === 'dashboard' && <BiomassOverviewPanel {...state} />}
          {activeTab === 'verra_audit' && (
            <VerraAuditPanel {...state} isLiveEoVerified={isLiveEoVerified} />
          )}
          {activeTab === 'tiered_verification' && <TieredVerificationPanel {...state} />}
          {activeTab === 'map' && <GisMapPanel {...state} />}
          {activeTab === 'dmrv_3d' && (
            <div className="h-[560px] w-full rounded-3xl overflow-hidden bg-bg-surface">
              <DmrvMapStudio
                drawPoints={state.drawPoints}
                setDrawPoints={state.setDrawPoints}
                isDrawing={state.isDrawing}
                basemap={state.basemap}
                setBasemap={state.setBasemap}
                activeLayer={state.activeLayer}
                layerConfig={LAYER_CONFIG}
                osmContext={state.selectedJob?.osm_context || null}
                osmOverlays={state.selectedJob?.osm_overlays || { leakage_belt: true, forest: true, water: true, roads: true, industrial: true }}
                baselineData={state.selectedJob?.baseline_data || state.dashboardData || null}
                donorPlotsGeoJson={state.selectedJob?.donor_plots_geojson || null}
                inspectedPixel={state.inspectedPixel}
                activeAlerts={state.activeAlerts}
                selectedJob={state.selectedJob}
                mapBounds={state.mapBounds}
                mapCenter={state.mapCenter}
                mapZoom={state.mapZoom}
                onPixelClick={state.handlePixelClick}
                onHoverCoords={state.setHoverCoords}
                onFinishDrawing={() => {
                  state.setIsDrawing(false);
                  state.handleRunAnalysis();
                }}
                analyzing={state.analyzing}
                isLight={state.isLight}
              />
            </div>
          )}
          {activeTab === 'satellite' && <SatelliteScenePanel {...state} />}
          {activeTab === 'drone_module' && (
            <DroneModulePanel isBn={isBn} projectType={projectType} />
          )}
          {activeTab === 'field_plots' && (
            <FieldPlotPanel isBn={isBn} projectType={projectType} />
          )}
          {activeTab === 'soil_lab' && (
            <SoilLabImportPanel isBn={isBn} projectType={projectType} />
          )}
          {activeTab === 'biochar_module' && (
            <BiocharModulePanel isBn={isBn} />
          )}
          {activeTab === 'grouped_solar' && (
            <GroupedSolarPanel isBn={isBn} />
          )}
          {activeTab === 'reports' && <ReportsPanel {...state} />}
          {activeTab === 'readiness_checklist' && (
            <ReadinessChecklistPanel isBn={isBn} />
          )}
          {activeTab === 'alerts' && <AlertsPanel {...state} />}
          {activeTab === 'settings' && <SettingsPanel {...state} />}
        </Suspense>
      </div>
    </div>
  );
};

export default CarbonMonitoring;
