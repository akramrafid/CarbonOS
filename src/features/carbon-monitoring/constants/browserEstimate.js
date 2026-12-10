import { ANALYSIS_ORIGIN } from './analysisContract.js';

// Fixed in code, not drawn from a cited table: the eco-zone biomass ranges come from geoUtils.getBangladeshEcoZone.
const CARBON_FRACTION = 0.475;
const CO2_PER_C = 44 / 12;
// Root-to-shoot ratios: 0.49 tropical mangrove (IPCC 2013 Wetlands Supplement), 0.24 otherwise.
const ROOT_SHOOT_MANGROVE = 0.49;
const ROOT_SHOOT_OTHER = 0.24;

const round = (v, d) => Number(v.toFixed(d));

/**
 * A browser default-factor estimate for a drawn boundary. It is a labelled estimate only: no satellite data,
 * no uncertainty, no baseline, no creditable volume, and it never feeds a ledger, signature or export.
 * @param {object} args
 * @param {{ zone: string, biomassMin: number, biomassMax: number }} args.ecoZone
 * @param {number} args.areaHa geodesic area of the boundary
 * @param {object} args.request project_name, analysis_type, start_date, end_date, polygon_geojson, bounds
 * @param {number} [args.createdAt]
 */
export function buildBrowserEstimate({ ecoZone, areaHa, request, createdAt = Date.now() }) {
  if (!(areaHa > 0)) throw new RangeError('The boundary has no area.');
  const isMangrove = ecoZone.zone.includes('Sundarbans');
  const stratum = isMangrove
    ? 'SUNDARBANS_MANGROVE'
    : (ecoZone.zone.includes('Chittagong') || ecoZone.zone.includes('Hill') ? 'TROPICAL_HILL_FOREST' : 'SAL_FOREST');
  const biomassPerHa = (ecoZone.biomassMin + ecoZone.biomassMax) / 2;
  const agbCarbon = round(biomassPerHa * CARBON_FRACTION, 2);

  return {
    id: `estimate-${createdAt}`,
    status: 'completed',
    origin: ANALYSIS_ORIGIN.BROWSER_ESTIMATE,
    ...request,
    created_at: new Date(createdAt).toISOString(),
    data_source: 'browser_default_factors',
    eo_pixel_verified: false,
    method_note: `Midpoint of the ${ecoZone.zone} biomass range (${ecoZone.biomassMin}–${ecoZone.biomassMax} Mg/ha) × carbon fraction ${CARBON_FRACTION}; above-ground only for tCO2e.`,
    result: {
      estimated_biomass: round(biomassPerHa, 2),
      estimated_carbon: agbCarbon,
      tonnes_co2e: round(agbCarbon * areaHa * CO2_PER_C, 2),
      avg_ndvi: null,
      forest_area_ha: areaHa,
      confidence: null,
      satellite_sources: null,
      forest_stratum: stratum,
      carbon_agb_tc_ha: agbCarbon,
      carbon_bgb_tc_ha: round(agbCarbon * (isMangrove ? ROOT_SHOOT_MANGROVE : ROOT_SHOOT_OTHER), 2),
      carbon_soc_tc_ha: null,
      carbon_lower_90: null,
      carbon_upper_90: null,
      relative_margin_of_error: null,
      verra_precision_discount_pct: null,
      conservative_creditable_tco2e: null,
    },
    baseline: null,
    provenance: null,
  };
}
