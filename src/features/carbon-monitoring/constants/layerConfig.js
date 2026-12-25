// The layers the analysis server can return per grid cell. `from` is the lowest value of a step: one colour per step,
// light to dark, the same in the map and in its legend. The first step has no lower end.
const GREEN = ['#8FC374', '#6DB054', '#459239', '#2A7028', '#134C1E'];
const BLUE = ['#88B6E2', '#5F9DD8', '#3B7FC2', '#235F9E', '#123E70'];
const OCHRE = ['#DBAC50', '#C18C2E', '#9E6D1B', '#784F12', '#50330A'];
const steps = (colors, from) => colors.map((color, i) => ({ color, from: from[i] }));

export const LAYER_CONFIG = {
  ndvi: { id: 'ndvi', field: 'ndvi', label: { en: 'Greenness (NDVI)', bn: 'সবুজতা (NDVI)' }, steps: steps(GREEN, [null, 0.15, 0.3, 0.52, 0.72]) },
  evi: { id: 'evi', field: 'evi', label: { en: 'Canopy greenness (EVI)', bn: 'গাছের আচ্ছাদনের সবুজতা (EVI)' }, steps: steps(GREEN, [null, 0.15, 0.3, 0.45, 0.55]) },
  ndwi: { id: 'ndwi', field: 'ndwi', label: { en: 'Surface water (NDWI)', bn: 'উপরিভাগের পানি (NDWI)' }, steps: steps(BLUE, [null, -0.15, 0, 0.1, 0.3]) },
  carbon_heatmap: { id: 'carbon_heatmap', field: 'carbon_total', label: { en: 'Modelled carbon, tC/ha', bn: 'মডেলকৃত কার্বন, tC/ha' }, steps: steps(OCHRE, [null, 25, 60, 120, 180]) },
};
