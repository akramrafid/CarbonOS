import React from 'react';
import { ANALYSIS_ORIGIN, describeAnalysisMethod, isExportable } from '../constants/analysisContract';
import { VerraControlBar } from './verra/VerraControlBar';
import { SpatialBoundaryCard } from './verra/SpatialBoundaryCard';
import { MultiPoolStockCard } from './verra/MultiPoolStockCard';
import { DynamicBaselineCard } from './verra/DynamicBaselineCard';
import { ConformalUncertaintyCard } from './verra/ConformalUncertaintyCard';
import { RemoteSensingCard } from './verra/RemoteSensingCard';
import { CryptographicLedgerCard } from './verra/CryptographicLedgerCard';
import { VvbAttestationCard } from './verra/VvbAttestationCard';
import { VerraSignModal } from './verra/VerraSignModal';
import { IllustrativeDataWatermark } from '../../../components/ui/DataProvenanceBadge';
import { PROJECT_PROFILES } from '../constants/projectProfiles';

export function VerraAuditPanel(props) {
  const {
    isLight,
    isBn,
    t,
    selectedJob,
    setSelectedJob,
    analysisHistory = [],
    ledgerStatus = {},
    verifyingLedger,
    handleVerifyChain,
    copiedHash,
    copyToClipboard,
    triggerDossierDownload,
    handleExportVM0047Bundle,
    showSignModal,
    setShowSignModal,
    signFormData,
    setSignFormData,
    handleGenerateKeypair,
    handleSubmitSignature,
    generatingKeys,
    signingLedger,
    showPrivateKey,
    setShowPrivateKey,
    generatedPublicKey,
    provenanceSignatures,
    projectType = 'MANGROVE',
    isLiveEoVerified = false
  } = props;

  // No sample job stands in: with nothing selected the dossier says so, and a missing figure stays missing.
  const currentJob = selectedJob || analysisHistory[0] || null;
  const method = describeAnalysisMethod(currentJob);
  const activeProfile = PROJECT_PROFILES[projectType] || PROJECT_PROFILES.MANGROVE;
  const isLiveRecord = Boolean(isLiveEoVerified && currentJob && currentJob.origin === ANALYSIS_ORIGIN.SERVER);
  const res = currentJob?.result || {};
  const base = currentJob?.baseline || {};
  const prov = currentJob?.provenance || null;

  const stratum = res.forest_stratum ?? null;
  const agb = res.carbon_agb_tc_ha ?? null;
  const bgb = res.carbon_bgb_tc_ha ?? null;
  const soc = res.carbon_soc_tc_ha ?? null;
  const totalPools = agb !== null && bgb !== null && soc !== null ? Number((agb + bgb + soc).toFixed(2)) : null;
  const share = (v) => (totalPools > 0 && v !== null ? Number(((v / totalPools) * 100).toFixed(1)) : null);

  const lower90 = res.carbon_lower_90 ?? null;
  const upper90 = res.carbon_upper_90 ?? null;
  const rme = res.relative_margin_of_error ?? null;
  const precisionDiscount = res.verra_precision_discount_pct ?? null;
  const conservativeVolume = res.conservative_creditable_tco2e ?? null;

  return (
    <>
      <div className="space-y-6">
        <IllustrativeDataWatermark
          status={isLiveRecord ? 'LIVE' : 'SIMULATED'}
          title={
            !currentJob
              ? `Carbon Engine (${activeProfile.methodologyCode}) — no analysis yet`
              : isLiveRecord
                ? `Server Satellite Run (${activeProfile.methodologyCode}) — Draft, not independently verified`
                : `Carbon Engine (${activeProfile.methodologyCode}) — Estimate, not verified credits`
          }
          description={
            !currentJob
              ? 'Run a server analysis or a labelled browser estimate to fill this dossier. Figures the server has not reported are shown as Not available.'
              : `${method.label}. Ground-truth plot calibration and third-party VVB attestation are required before credit issuance.`
          }
          sourceNote={`${activeProfile.allometry} · Pools: ${activeProfile.pools.join(', ')}`}
        />

        {/* AUDITOR CONTROL BAR */}
        <VerraControlBar
          isLight={isLight}
          currentJob={currentJob}
          analysisHistory={analysisHistory}
          setSelectedJob={setSelectedJob}
          ledgerStatus={ledgerStatus}
          triggerDossierDownload={triggerDossierDownload}
          activeProfile={activeProfile}
          canExport={isExportable(currentJob)}
        />

        {/* 7-SECTION AUDIT DOSSIER GRID (High-Density Layout) */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <SpatialBoundaryCard
            isLight={isLight}
            currentJob={currentJob || {}}
            res={res}
            stratum={stratum ?? 'Not available'}
            copyToClipboard={copyToClipboard}
          />

          <MultiPoolStockCard
            isLight={isLight}
            agb={agb}
            bgb={bgb}
            soc={soc}
            totalPools={totalPools}
            agbPct={share(agb)}
            bgbPct={share(bgb)}
            socPct={share(soc)}
            method={method}
          />

          <DynamicBaselineCard
            isLight={isLight}
            counterfactual={base.counterfactual_carbon_tc_ha ?? null}
            grossAdditionality={base.gross_additionality_tco2e ?? null}
            leakageBelt={base.leakage_belt_area_ha ?? null}
            leakageRisk={base.leakage_risk_rating ?? null}
            leakageDeduction={base.leakage_deduction_tco2e ?? null}
            bufferPct={base.buffer_deduction_pct ?? null}
            bufferWithheld={base.buffer_withheld_tco2e ?? null}
            netCreditable={base.net_creditable_tco2e ?? null}
          />

          <ConformalUncertaintyCard
            isLight={isLight}
            lower90={lower90}
            upper90={upper90}
            rme={rme}
            precisionDiscount={precisionDiscount}
            conservativeVolume={conservativeVolume}
          />

          <RemoteSensingCard isLight={isLight} job={currentJob} />

          <CryptographicLedgerCard
            isLight={isLight}
            prov={prov}
            ledgerStatus={ledgerStatus}
            canExport={isExportable(currentJob)}
            copyToClipboard={copyToClipboard}
            copiedHash={copiedHash}
            provenanceSignatures={provenanceSignatures || currentJob?.provenance_signatures || []}
            handleVerifyChain={handleVerifyChain}
            verifyingLedger={verifyingLedger}
            handleExportVM0047Bundle={handleExportVM0047Bundle}
            setShowSignModal={setShowSignModal}
          />

          <VvbAttestationCard isLight={isLight} />
        </div>
      </div>

      <VerraSignModal
        isOpen={showSignModal}
        onClose={() => setShowSignModal(false)}
        isLight={isLight}
        selectedJob={selectedJob}
        generatedPublicKey={generatedPublicKey}
        copyToClipboard={copyToClipboard}
        signFormData={signFormData}
        setSignFormData={setSignFormData}
        handleGenerateKeypair={handleGenerateKeypair}
        generatingKeys={generatingKeys}
        showPrivateKey={showPrivateKey}
        setShowPrivateKey={setShowPrivateKey}
        handleSubmitSignature={handleSubmitSignature}
        signingLedger={signingLedger}
      />
    </>
  );
}

export default VerraAuditPanel;
