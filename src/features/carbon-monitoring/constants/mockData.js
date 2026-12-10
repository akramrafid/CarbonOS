// Default dMRV v2 Verification Tasks (Treeconomy Pattern: W > 0.35 trigger)
export const DEFAULT_VERIFICATION_TASKS = [
  {
    id: 1,
    project_id: "sundarbans-b2",
    parcel_id: "SUND-P04",
    relative_width: 0.428,
    carbon_estimate: 118.4,
    uncertainty_lower: 93.1,
    uncertainty_upper: 143.8,
    dispatched_at: "2026-09-15T08:30:00Z",
    status: "pending",
    priority: "HIGH",
    recommended_action: "Relative uncertainty width (W=0.43 > 0.35) exceeds Verra VM0047 Tier-3 limit. High priority UAV LiDAR scan required.",
    survey_result: null
  },
  {
    id: 2,
    project_id: "sundarbans-b2",
    parcel_id: "SUND-P09",
    relative_width: 0.375,
    carbon_estimate: 104.2,
    uncertainty_lower: 84.6,
    uncertainty_upper: 123.7,
    dispatched_at: "2026-09-14T11:15:00Z",
    status: "pending",
    priority: "HIGH",
    recommended_action: "Conformal interval width exceeds threshold (W=0.38 > 0.35). Dispatch drone survey for canopy height recalibration.",
    survey_result: null
  },
  {
    id: 3,
    project_id: "sundarbans-b2",
    parcel_id: "SUND-P01",
    relative_width: 0.282,
    carbon_estimate: 142.1,
    uncertainty_lower: 122.0,
    uncertainty_upper: 162.1,
    dispatched_at: "2026-09-10T09:00:00Z",
    status: "completed",
    priority: "RESOLVED",
    recommended_action: "UAV LiDAR survey ingested. Conformal width tightened to W=0.19.",
    survey_result: {
      sensor_model: "DJI Zenmuse L1 LiDAR",
      surveyed_biomass: 248.6,
      resolution_cm: 5.0,
      operator_id: "UAV-TECH-BD-04",
      calibrated_at: "2026-09-12T14:20:00Z"
    }
  }
];

// Default Model Architecture Settings (Kanop Sensor Fusion with Real-Data Gate)
export const DEFAULT_MODEL_SETTINGS = {
  active_model: "random_forest",
  xgboost_available: false,
  fusion_model_available: true,
  fusion_model_loaded: false,
  fusion_model_status: "gated_insufficient_real_data",
  fusion_gate_threshold: 150,
  feature_names: [
    "B2_blue", "B3_green", "B4_red", "B8_nir", "B5_re1", "B6_re2", 
    "B11_swir1", "B12_swir2", "ndvi", "evi", "ndwi", "savi", "ndbi", 
    "S1_vv", "S1_vh", "S1_ratio", "tree_height"
  ],
  model_version: "2.0.0-dmrv",
  model_trained_on: "NFI-Sovereign-Ground-Truth"
};
