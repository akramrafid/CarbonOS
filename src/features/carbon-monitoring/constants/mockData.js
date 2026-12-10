// Model settings shown until GET /api/carbon/settings answers (fusion stays gated without real plots)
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
  // Until the server answers, nothing about the model's version or training data is known.
  model_version: null,
  model_trained_on: null
};
