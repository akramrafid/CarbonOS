// Map layers the analysis server can return per grid cell. Colours match the grid fill in DmrvMapStudio.
export const LAYER_CONFIG = {
  ndvi: {
    id: 'ndvi', label: { en: 'Greenness (NDVI)', bn: 'সবুজতা (NDVI)' },
    gradientCSS: 'linear-gradient(to top, #78350F, #F59E0B, #84CC16, #00C853)', ticks: ['0.85', '0.50', '0.15'],
  },
  evi: {
    id: 'evi', label: { en: 'Canopy greenness (EVI)', bn: 'গাছের আচ্ছাদনের সবুজতা (EVI)' },
    gradientCSS: 'linear-gradient(to top, #A16207, #EAB308, #22C55E, #15803D)', ticks: ['0.75', '0.45', '0.10'],
  },
  ndwi: {
    id: 'ndwi', label: { en: 'Surface water (NDWI)', bn: 'উপরিভাগের পানি (NDWI)' },
    gradientCSS: 'linear-gradient(to top, #D97706, #38BDF8, #0284C7, #0C4A6E)', ticks: ['+0.70', '+0.25', '-0.20'],
  },
  carbon_heatmap: {
    id: 'carbon_heatmap', label: { en: 'Modelled carbon, tC/ha', bn: 'মডেলকৃত কার্বন, tC/ha' },
    gradientCSS: 'linear-gradient(to top, #1E1B4B, #7C3AED, #EC4899, #F59E0B, #FBBF24)', ticks: ['150+', '85', '25'],
  },
};
