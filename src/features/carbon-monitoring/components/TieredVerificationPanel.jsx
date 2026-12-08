import React from 'react';
import { TieredHeaderCard } from './tiered/TieredHeaderCard';
import { TieredStatsRow } from './tiered/TieredStatsRow';
import { VerificationTasksTable } from './tiered/VerificationTasksTable';
import { DroneSurveyModal } from './tiered/DroneSurveyModal';
import { IllustrativeDataWatermark } from '../../../components/ui/DataProvenanceBadge';

export function TieredVerificationPanel(props) {
  const {
    isLight,
    isBn,
    t,
    verificationTasks = [],
    droneFormData,
    setDroneFormData,
    submittingDrone,
    handleCompleteDroneSurvey,
    triggerLocalBundleDownload,
    selectedTaskForDrone,
    setSelectedTaskForDrone,
    fetchVerificationTasks,
    loadingTasks
  } = props;

  return (
    <>
      <div className="space-y-6">
        <IllustrativeDataWatermark
          status="MOCK"
          title={
            isBn
              ? 'এআই ও হিউম্যান-ইন-দ্য-লুপ QA প্যানেল — MOCK / প্রোটোটাইপ'
              : 'AI Upscaling & Human-in-the-Loop QA Queue — Prototype (No Auto-Approval)'
          }
          description={
            isBn
              ? 'কার্বন হিসাব সম্পূর্ণ নির্ধারিত (deterministic) সমীকরণে হয়। AI কেবল input অনুমান ও anomaly ফ্ল্যাগ করে; বিশেষজ্ঞ অনুমোদন ছাড়া কোনো ফলাফল চূড়ান্ত হয় না।'
              : 'Carbon accounting equations remain strictly deterministic. AI assists biomass upscaling, crown detection, and QA anomaly triage with spatial cross-validation and confidence intervals; human expert sign-off is mandatory before any estimate is finalized.'
          }
          sourceNote="Phase 0: Pre-trained baseline -> Phase 1: Local pilot plot calibration (n >= 20) -> Phase 2: Annual drift retrain"
        />

        {/* Header Banner: Treeconomy Architecture Pattern */}
        <TieredHeaderCard
          isLight={isLight}
          fetchVerificationTasks={fetchVerificationTasks}
          loadingTasks={loadingTasks}
        />

        {/* 4 Summary Stat Cards */}
        <TieredStatsRow
          isLight={isLight}
          verificationTasks={verificationTasks}
        />

        {/* Verification Tasks Table Card */}
        <VerificationTasksTable
          isLight={isLight}
          verificationTasks={verificationTasks}
          setSelectedTaskForDrone={setSelectedTaskForDrone}
        />
      </div>

      {/* UAV LiDAR Survey Calibration Intake Modal */}
      <DroneSurveyModal
        selectedTask={selectedTaskForDrone}
        onClose={() => setSelectedTaskForDrone(null)}
        isLight={isLight}
        droneFormData={droneFormData}
        setDroneFormData={setDroneFormData}
        handleCompleteDroneSurvey={handleCompleteDroneSurvey}
        submittingDrone={submittingDrone}
      />
    </>
  );
}

export default TieredVerificationPanel;
