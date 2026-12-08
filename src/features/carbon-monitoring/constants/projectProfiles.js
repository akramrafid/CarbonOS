/**
 * Unified Digital MRV Project Profiles & Deterministic Helpers
 * Implements the single-platform project-type switch (ARR / Mangrove / Biochar)
 * and 10-screen Forest Department demo workflow specification.
 */

export const PROJECT_PROFILES = {
  ARR: {
    id: 'ARR',
    shortLabel: 'ARR',
    nameEn: 'Afforestation, Reforestation & Revegetation (ARR)',
    nameBn: 'বনায়ন ও পুনঃবনায়ন (ARR)',
    methodologyCode: 'Verra VM0047 (v1.0)',
    methodologySummary: 'ARR Using Dynamic Baselines + IPCC 2006/2019 Refinement',
    allometry: 'Chave et al. (2014) pantropical / Bangladesh Forest Dept local equations',
    soilCoreDepthCm: 30,
    soilDepthIntervals: ['0-15', '15-30'],
    pools: ['AGB (Trees)', 'BGB (Roots)', 'Deadwood', 'Litter', 'SOC (0-30 cm)'],
    droneFocus: 'Seedling survival %, mortality gap map, species/land-cover class, CHM = DSM - DTM',
    fieldSpecifics: 'Land preparation, planting date, species mix, spacing, non-tree baseline vegetation, fire/grazing pressure',
    hydrologyRequired: false,
    defaultStratum: 'TROPICAL_HILL_ARR',
    defaultLocation: 'Chittagong Hill Tracts / Upland ARR Pilot'
  },
  MANGROVE: {
    id: 'MANGROVE',
    shortLabel: 'Mangrove',
    nameEn: 'Tidal Wetland & Mangrove Restoration',
    nameBn: 'ম্যানগ্রোভ ও উপকূলীয় জলাভূমি (VM0033)',
    methodologyCode: 'Verra VM0033 (v2.1)',
    methodologySummary: 'Tidal Wetland and Seagrass Restoration + IPCC 2013 Wetlands Supplement',
    allometry: 'Komiyama et al. (2005 / 2008) mangrove species-specific & general equations',
    soilCoreDepthCm: 100,
    soilDepthIntervals: ['0-15', '15-30', '30-50', '50-100'],
    pools: ['AGB (Mangrove)', 'BGB (Pneumatophores & Roots)', 'Deadwood', 'Litter', 'SOC (0-100 cm Peat/Sediment)'],
    droneFocus: 'Low-tide zonation, canopy gap detection, coastal erosion/accretion edge, CHM = DSM - DTM',
    fieldSpecifics: 'Tidal regime, inundation frequency, porewater salinity (ppt), redox potential (Eh), water table, CH4/N2O defaults',
    hydrologyRequired: true,
    defaultStratum: 'SUNDARBANS_MANGROVE',
    defaultLocation: 'Sundarbans Coastal Blue Carbon Zone'
  },
  BIOCHAR: {
    id: 'BIOCHAR',
    shortLabel: 'Biochar',
    nameEn: 'Biochar Carbon Removal (CHT / Agricultural Residue)',
    nameBn: 'বায়োচার কার্বন অপসারণ (VM0044 / Puro)',
    methodologyCode: 'Verra VM0044 / Puro.earth Biochar',
    methodologySummary: 'Serial-tracked Feedstock -> Pyrolysis -> ISO 17025 Lab H/C_org -> GPS Soil Application',
    allometry: 'Deterministic batch permanence factor F_perm(T_pyro, H/C_org, T_soil)',
    soilCoreDepthCm: 30,
    soilDepthIntervals: ['0-15', '15-30'],
    pools: ['Stable Organic Carbon (C_org)', 'Permanence Discount (F_perm)', 'Project Emissions (Fuel/Transport)', 'Baseline Burn/Decay'],
    droneFocus: 'Optional parcel verification orthomosaic for receiving farm polygons',
    fieldSpecifics: 'Weighbridge feedstock mass, moisture %, kiln thermocouple log, H/C_org <= 0.70 lab cert, GPS application photos & recipient signature',
    hydrologyRequired: false,
    defaultStratum: 'BIOCHAR_SOIL_APPLICATION',
    defaultLocation: 'CHT Boichitra Biochar Pilot Cluster'
  }
};

export const PROJECT_TYPE_LIST = [
  PROJECT_PROFILES.MANGROVE,
  PROJECT_PROFILES.ARR,
  PROJECT_PROFILES.BIOCHAR
];

/**
 * Canonical 10-screen Forest Department demo script (Section 10 of meeting agenda).
 * Every screen declares an explicit provenance tag: LIVE | SIMULATED | MOCK | ROADMAP | INFO.
 */
export const DEMO_10_SCREENS = [
  {
    step: 1,
    tabId: 'map',
    titleEn: 'Project Setup',
    titleBn: 'প্রজেক্ট সেটআপ',
    summaryEn: 'Boundary map & ARR / Mangrove / Biochar switch',
    provenance: 'LIVE'
  },
  {
    step: 2,
    tabId: 'satellite',
    titleEn: 'Satellite Dashboard',
    titleBn: 'স্যাটেলাইট ড্যাশবোর্ড',
    summaryEn: 'Sentinel-2 NDVI time series, change map & Sentinel-1 SAR',
    provenance: 'LIVE'
  },
  {
    step: 3,
    tabId: 'drone_module',
    titleEn: 'Drone Module',
    titleBn: 'ড্রোন মডিউল',
    summaryEn: 'Orthomosaic, DSM/DTM/CHM, tree count & GCP RMSE',
    provenance: 'SIMULATED'
  },
  {
    step: 4,
    tabId: 'field_plots',
    titleEn: 'Field App',
    titleBn: 'ফিল্ড অ্যাপ',
    summaryEn: 'Offline nested plot form, DBH validation & QA flags',
    provenance: 'MOCK'
  },
  {
    step: 5,
    tabId: 'soil_lab',
    titleEn: 'Soil Lab Import',
    titleBn: 'সয়েল ল্যাব ইমপোর্ট',
    summaryEn: 'Depth cores (0-100 cm), QR chain-of-custody & SOC calc',
    provenance: 'SIMULATED'
  },
  {
    step: 6,
    tabId: 'verra_audit',
    titleEn: 'Carbon Engine',
    titleBn: 'কার্বন ইঞ্জিন',
    summaryEn: '5-pool deterministic formulas & Monte Carlo uncertainty',
    provenance: 'SIMULATED'
  },
  {
    step: 7,
    tabId: 'biochar_module',
    titleEn: 'Biochar',
    titleBn: 'বায়োচার',
    summaryEn: 'Batch serial traceability & H/C_org <= 0.70 gate',
    provenance: 'MOCK'
  },
  {
    step: 8,
    tabId: 'tiered_verification',
    titleEn: 'AI & QA Panel',
    titleBn: 'এআই ও কিউএ প্যানেল',
    summaryEn: 'Model version, confidence intervals & human review queue',
    provenance: 'MOCK'
  },
  {
    step: 9,
    tabId: 'reports',
    titleEn: 'Audit Trail & Export',
    titleBn: 'অডিট ট্রেইল ও রিপোর্ট',
    summaryEn: 'SHA-256 lineage, Draft PDD/MR & VVB evidence pack',
    provenance: 'ROADMAP'
  },
  {
    step: 10,
    tabId: 'readiness_checklist',
    titleEn: 'Readiness Checklist',
    titleBn: 'প্রস্তুতি চেকলিস্ট',
    summaryEn: 'What is built vs. needed from Forest Dept & Q&A prep',
    provenance: 'INFO'
  }
];

/**
 * Exact Soil Organic Carbon stock formula from Forest Dept MRV specification:
 *   SOC (tC/ha) = Bulk Density (g/cm3) * Depth (cm) * Organic Carbon (%)
 * Unit proof: 1 g/cm3 * 1 cm * 1 ha (1e8 cm2) = 100 t soil/ha; * (C% / 100) = 1 tC/ha.
 */
export function calculateSocStockTcHa(bulkDensityGCm3, depthCm, organicCarbonPct) {
  const bd = Number(bulkDensityGCm3);
  const depth = Number(depthCm);
  const cPct = Number(organicCarbonPct);
  if (!Number.isFinite(bd) || !Number.isFinite(depth) || !Number.isFinite(cPct)) return null;
  if (bd <= 0 || depth <= 0 || cPct < 0 || cPct > 100) return null;
  return Number((bd * depth * cPct).toFixed(2));
}

/**
 * Fail-closed biochar permanence & contaminant gate (IBI / EBC / Puro.earth / VM0044).
 * Rejects any batch with H/C_org > 0.70 or failed heavy metals / PAH screening.
 */
export function evaluateBiocharPermanenceGate({
  hCOrgRatio,
  heavyMetalsPass,
  pahPass,
  soilTempC = 25
}) {
  const ratio = Number(hCOrgRatio);
  if (!Number.isFinite(ratio) || ratio <= 0) {
    return {
      eligible: false,
      permanenceFactor: null,
      status: 'BLOCKED_MISSING_LAB',
      reason: 'ISO 17025 lab H/C_org molar ratio is required before credit estimation.'
    };
  }
  if (ratio > 0.7) {
    return {
      eligible: false,
      permanenceFactor: 0,
      status: 'REJECTED_HC_ORG_THRESHOLD',
      reason: `H/C_org molar ratio ${ratio.toFixed(2)} exceeds maximum threshold 0.70 (IBI/EBC/VM0044).`
    };
  }
  if (heavyMetalsPass !== true || pahPass !== true) {
    return {
      eligible: false,
      permanenceFactor: 0,
      status: 'REJECTED_CONTAMINANT_CHECK',
      reason: 'Batch failed or lacks IBI/EBC heavy-metals and PAH compliance clearance.'
    };
  }
  // Conservative IPCC 2019 / Woolf et al. linear permanence factor for tropical soil (default 25 C)
  const fPerm = Math.max(0.5, Math.min(0.89, Number((1.04 - 0.64 * ratio - (soilTempC > 20 ? 0.03 : 0)).toFixed(3))));
  return {
    eligible: true,
    permanenceFactor: fPerm,
    status: 'ELIGIBLE_PENDING_VVB',
    reason: `Passes H/C_org <= 0.70 (${ratio.toFixed(2)}), heavy metals, and PAH checks (draft estimate, pending VVB).`
  };
}
