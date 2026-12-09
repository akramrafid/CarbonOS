import fs from 'node:fs';
import path from 'node:path';

const CDSE_TOKEN_URL =
  'https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token';
const CDSE_CATALOGUE_URL =
  'https://catalogue.dataspace.copernicus.eu/odata/v1/Products';
const CDSE_STATISTICS_URL =
  'https://sh.dataspace.copernicus.eu/api/v1/statistics';

const S2_STATISTICS_EVALSCRIPT = `//VERSION=3
function setup() {
  return {
    input: [{
      bands: ["B02","B03","B04","B05","B06","B07","B08","B8A","B11","B12","SCL","dataMask"],
      units: [
        "REFLECTANCE","REFLECTANCE","REFLECTANCE","REFLECTANCE","REFLECTANCE",
        "REFLECTANCE","REFLECTANCE","REFLECTANCE","REFLECTANCE","REFLECTANCE",
        "DN","DN"
      ]
    }],
    output: [
      { id: "indices", bands: 5, sampleType: "FLOAT32" },
      { id: "bands", bands: 10, sampleType: "FLOAT32" },
      { id: "dataMask", bands: 1 }
    ]
  };
}
function evaluatePixel(s) {
  let valid = s.dataMask === 1 && s.SCL !== 3 && s.SCL !== 8 && s.SCL !== 9 && s.SCL !== 10 && s.SCL !== 11;
  let ndvi = (s.B08 - s.B04) / (s.B08 + s.B04 + 1e-6);
  let evi = 2.5 * (s.B08 - s.B04) / (s.B08 + 6.0 * s.B04 - 7.5 * s.B02 + 1.0 + 1e-6);
  let ndwi = (s.B03 - s.B08) / (s.B03 + s.B08 + 1e-6);
  let savi = 1.5 * (s.B08 - s.B04) / (s.B08 + s.B04 + 0.5 + 1e-6);
  let ndbi = (s.B11 - s.B08) / (s.B11 + s.B08 + 1e-6);
  return {
    indices: [ndvi, evi, ndwi, savi, ndbi],
    bands: [s.B02, s.B03, s.B04, s.B05, s.B06, s.B07, s.B08, s.B8A, s.B11, s.B12],
    dataMask: [valid ? 1 : 0]
  };
}`;

const S1_STATISTICS_EVALSCRIPT = `//VERSION=3
function setup() {
  return {
    input: [{ bands: ["VV","VH","dataMask"] }],
    output: [
      { id: "sar", bands: 2, sampleType: "FLOAT32" },
      { id: "dataMask", bands: 1 }
    ]
  };
}
function evaluatePixel(s) {
  let valid = s.dataMask === 1 && s.VV > 0 && s.VH > 0;
  let vvDb = valid ? 10 * Math.log10(s.VV) : 0;
  let vhDb = valid ? 10 * Math.log10(s.VH) : 0;
  return { sar: [vvDb, vhDb], dataMask: [valid ? 1 : 0] };
}`;

let cachedToken = null;
let cachedTokenExpiryMs = 0;
let pendingAuthPromise = null;

function parseEnvFile(filePath) {
  try {
    if (!fs.existsSync(filePath)) return {};
    const out = {};
    const text = fs.readFileSync(filePath, 'utf8');
    for (const rawLine of text.split(/\r?\n/)) {
      const line = rawLine.trim();
      if (!line || line.startsWith('#')) continue;
      const eq = line.indexOf('=');
      if (eq <= 0) continue;
      const key = line.slice(0, eq).trim();
      let val = line.slice(eq + 1).trim();
      if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
        val = val.slice(1, -1);
      }
      out[key] = val;
    }
    return out;
  } catch {
    return {};
  }
}

export function loadCopernicusCredentials() {
  let username = (process.env.COPERNICUS_USERNAME || '').trim();
  let password = (process.env.COPERNICUS_PASSWORD || '').trim();
  if (username && password) {
    return { username, password };
  }

  // Fallback for local dev where Copernicus credentials live in inference/.env
  const cwd = process.cwd();
  const candidates = [
    path.join(cwd, 'inference', '.env'),
    path.join(cwd, '.env.local'),
    path.join(cwd, '.env'),
  ];
  for (const file of candidates) {
    const parsed = parseEnvFile(file);
    if (!username && parsed.COPERNICUS_USERNAME) username = parsed.COPERNICUS_USERNAME.trim();
    if (!password && parsed.COPERNICUS_PASSWORD) password = parsed.COPERNICUS_PASSWORD.trim();
    if (username && password) break;
  }

  return username && password ? { username, password } : null;
}

async function getCopernicusAccessToken(forceRefresh = false) {
  if (!forceRefresh && cachedToken && Date.now() < cachedTokenExpiryMs - 60_000) {
    return cachedToken;
  }
  if (!forceRefresh && pendingAuthPromise) {
    return pendingAuthPromise;
  }

  const creds = loadCopernicusCredentials();
  if (!creds) {
    return null;
  }

  pendingAuthPromise = (async () => {
    try {
      const body = new URLSearchParams({
        client_id: 'cdse-public',
        grant_type: 'password',
        username: creds.username,
        password: creds.password,
      });
      const res = await fetch(CDSE_TOKEN_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: body.toString(),
        signal: AbortSignal.timeout(15_000),
      });
      if (!res.ok) return null;
      const json = await res.json();
      if (!json?.access_token) return null;
      cachedToken = json.access_token;
      cachedTokenExpiryMs = Date.now() + (Number(json.expires_in) || 600) * 1000;
      return cachedToken;
    } catch {
      return null;
    } finally {
      pendingAuthPromise = null;
    }
  })();

  return pendingAuthPromise;
}

async function queryCdseStatistics(payload, token) {
  const exec = async (tok) =>
    fetch(CDSE_STATISTICS_URL, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${tok}`,
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(22_000),
    });

  try {
    let res = await exec(token);
    if (res.status === 401) {
      const refreshed = await getCopernicusAccessToken(true);
      if (!refreshed) return null;
      res = await exec(refreshed);
    }
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

async function searchCdseProducts(bbox, startDate, endDate, platform) {
  const [b0, b1, b2, b3] = bbox;
  const sDate = `${startDate}T00:00:00.000Z`;
  const eDate = `${endDate}T23:59:59.999Z`;
  const wkt = `POLYGON((${b0} ${b1}, ${b2} ${b1}, ${b2} ${b3}, ${b0} ${b3}, ${b0} ${b1}))`;
  const collection = platform === 'Sentinel2' ? 'SENTINEL-2' : 'SENTINEL-1';
  const productType = platform === 'Sentinel2' ? 'S2MSI2A' : 'IW_GRDH_1S';
  const filter =
    `Collection/Name eq '${collection}' ` +
    `and ContentDate/Start gt ${sDate} and ContentDate/Start lt ${eDate} ` +
    `and OData.CSC.Intersects(area=geography'SRID=4326;${wkt}') ` +
    `and Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/Value eq '${productType}')`;

  const url = `${CDSE_CATALOGUE_URL}?${new URLSearchParams({
    $filter: filter,
    $top: '5',
    $orderby: 'ContentDate/Start desc',
  }).toString()}`;

  try {
    const res = await fetch(url, { signal: AbortSignal.timeout(15_000) });
    if (!res.ok) return [];
    const json = await res.json();
    return Array.isArray(json?.value) ? json.value : [];
  } catch {
    return [];
  }
}

function parseS2Stats(rawJson) {
  const first = rawJson?.data?.[0];
  const outputs = first?.outputs;
  if (!outputs) return null;

  const idxBands = outputs.indices?.bands || {};
  const b0Stats = idxBands.B0?.stats || {};
  const sampleCount = Number(b0Stats.sampleCount || 0);
  const noDataCount = Number(b0Stats.noDataCount || 0);
  const validCount = Math.max(0, sampleCount - noDataCount);
  const rawNdvi = b0Stats.mean;
  if (validCount === 0 || rawNdvi === null || rawNdvi === undefined || Number.isNaN(Number(rawNdvi))) {
    return null;
  }

  // A missing index stays null: it is not observed, so it must not read as zero.
  const getMean = (bands, key) => {
    const val = bands?.[key]?.stats?.mean;
    return val === null || val === undefined || Number.isNaN(Number(val)) ? null : Number(val);
  };

  return {
    ndvi: Number(rawNdvi),
    evi: getMean(idxBands, 'B1'),
    ndwi: getMean(idxBands, 'B2'),
    savi: getMean(idxBands, 'B3'),
    ndbi: getMean(idxBands, 'B4'),
    sampleCount,
    validPixelCount: validCount,
    validPixelRatio: Number((validCount / Math.max(1, sampleCount)).toFixed(3)),
  };
}

function parseS1Stats(rawJson) {
  const sarBands = rawJson?.data?.[0]?.outputs?.sar?.bands;
  if (!sarBands) return { vv: null, vh: null };
  const vvStats = sarBands.B0?.stats || {};
  const vhStats = sarBands.B1?.stats || {};
  const valid = Math.max(0, Number(vvStats.sampleCount || 0) - Number(vvStats.noDataCount || 0));
  if (valid === 0 || vvStats.mean == null || vhStats.mean == null) {
    return { vv: null, vh: null };
  }
  const vv = Number(vvStats.mean);
  const vh = Number(vhStats.mean);
  if (Number.isNaN(vv) || Number.isNaN(vh)) return { vv: null, vh: null };
  return { vv, vh };
}

function determineStratum(lat, lng) {
  if (lat >= 21.4 && lat <= 22.65 && lng >= 88.9 && lng <= 90.1) {
    return 'SUNDARBANS_MANGROVE';
  }
  if ((lat >= 21.0 && lat <= 23.9 && lng >= 91.5) || (lat >= 24.0 && lng >= 91.4)) {
    return 'TROPICAL_MOIST_FOREST';
  }
  return 'COASTAL_AGROFORESTRY';
}

function classifyNonForest(ndvi, ndwi) {
  if (ndvi >= 0.12) return null;
  if (ndwi === null) return 'NON_VEGETATED';
  return ndwi > 0.05 ? 'OPEN_WATER' : 'BARREN_OR_URBAN';
}

const STRATUM_PARAMS = {
  SUNDARBANS_MANGROVE: { rootShoot: 0.49, cf: 0.47, bd: 0.82, baseSoc: 2.4, socNdvi: 0.6, maxAgb: 340 },
  TROPICAL_MOIST_FOREST: { rootShoot: 0.235, cf: 0.47, bd: 1.15, baseSoc: 0.9, socNdvi: 0.4, maxAgb: 320 },
  COASTAL_AGROFORESTRY: { rootShoot: 0.28, cf: 0.46, bd: 1.25, baseSoc: 0.55, socNdvi: 0.3, maxAgb: 210 },
};

function estimatePoolsFromCopernicus({ lat, lng, ndvi, evi, ndwi, vh }) {
  const baseStratum = determineStratum(lat, lng);
  const nonForest = classifyNonForest(ndvi, ndwi);

  if (nonForest) {
    return {
      forestStratum: nonForest,
      biomassAgb: 0,
      biomassTotal: 0,
      carbonAgb: 0,
      carbonBgb: 0,
      carbonSoc: 0,
      carbonTotal: 0,
      treeHeight: 0,
    };
  }

  const p = STRATUM_PARAMS[baseStratum] || STRATUM_PARAMS.COASTAL_AGROFORESTRY;
  const vegSignal = Math.max(0, Math.min(1, (ndvi - 0.12) / 0.78));
  const eviBoost = typeof evi === 'number' ? Math.max(0, Math.min(1, evi / 0.65)) : vegSignal;
  const sarBoost =
    typeof vh === 'number' && !Number.isNaN(vh)
      ? Math.max(0, Math.min(1, (vh + 22) / 12))
      : vegSignal;

  // Heuristic optical + SAR index scaled to a per-stratum AGB ceiling; root:shoot and carbon fraction are IPCC
  // default (Tier 1) values. Not calibrated against field plots, so outputs are uncalibrated estimates.
  const composite = 0.55 * vegSignal + 0.25 * eviBoost + 0.20 * sarBoost;
  const biomassAgb = Math.max(0, p.maxAgb * Math.pow(composite, 1.15));
  const biomassBgb = biomassAgb * p.rootShoot;
  const carbonAgb = biomassAgb * p.cf;
  const carbonBgb = biomassBgb * p.cf;
  const socPct = p.baseSoc + Math.max(0, ndvi) * p.socNdvi;
  const carbonSoc = p.bd * 100.0 * socPct;
  const treeHeight = Math.max(1.0, (ndvi - 0.12) * 24.0);

  return {
    forestStratum: baseStratum,
    biomassAgb,
    biomassTotal: biomassAgb + biomassBgb,
    carbonAgb,
    carbonBgb,
    carbonSoc,
    carbonTotal: carbonAgb + carbonBgb + carbonSoc,
    treeHeight,
  };
}

function isoDateDaysAgo(days) {
  const d = new Date(Date.now() - days * 86_400_000);
  return d.toISOString().slice(0, 10);
}

/**
 * Queries live 10m Sentinel-2 L2A & Sentinel-1 GRD pixel statistics + OData scenes
 * directly from Copernicus Data Space Ecosystem (CDSE).
 */
export async function inspectPixelWithCopernicus(lat, lng, options = {}) {
  const token = await getCopernicusAccessToken();
  if (!token) {
    return {
      ok: false,
      status: 503,
      error: 'Copernicus CDSE credentials missing or authentication failed.',
    };
  }

  const endDate = options.endDate || isoDateDaysAgo(0);
  const startDate = options.startDate || isoDateDaysAgo(90);
  const delta = 0.0005;
  const bbox = [lng - delta, lat - delta, lng + delta, lat + delta];
  const spanX = Math.max(0.0005, bbox[2] - bbox[0]);
  const spanY = Math.max(0.0005, bbox[3] - bbox[1]);
  const s2ResX = Math.max(0.0001, spanX / 64);
  const s2ResY = Math.max(0.0001, spanY / 64);
  const s1ResX = Math.max(0.0002, spanX / 48);
  const s1ResY = Math.max(0.0002, spanY / 48);

  const buildS2Payload = (sDate, eDate, cloudCap) => {
    const days = Math.max(1, Math.round((new Date(eDate).getTime() - new Date(sDate).getTime()) / 86_400_000));
    const dataFilter = { mosaickingOrder: 'leastCC' };
    if (cloudCap !== null) dataFilter.maxCloudCoverage = cloudCap;
    return {
      input: {
        bounds: { bbox },
        data: [{ type: 'sentinel-2-l2a', dataFilter }],
      },
      aggregation: {
        timeRange: { from: `${sDate}T00:00:00Z`, to: `${eDate}T23:59:59Z` },
        aggregationInterval: { of: `P${days}D` },
        evalscript: S2_STATISTICS_EVALSCRIPT,
        resx: s2ResX,
        resy: s2ResY,
      },
    };
  };

  const days = Math.max(1, Math.round((new Date(endDate).getTime() - new Date(startDate).getTime()) / 86_400_000));
  const s1Payload = {
    input: {
      bounds: { bbox },
      data: [{ type: 'sentinel-1-grd' }],
    },
    aggregation: {
      timeRange: { from: `${startDate}T00:00:00Z`, to: `${endDate}T23:59:59Z` },
      aggregationInterval: { of: `P${days}D` },
      evalscript: S1_STATISTICS_EVALSCRIPT,
      resx: s1ResX,
      resy: s1ResY,
    },
  };

  const [s2Raw, s1Raw, s2Products, s1Products] = await Promise.all([
    queryCdseStatistics(buildS2Payload(startDate, endDate, 40), token),
    queryCdseStatistics(s1Payload, token),
    searchCdseProducts(bbox, startDate, endDate, 'Sentinel2'),
    searchCdseProducts(bbox, startDate, endDate, 'Sentinel1'),
  ]);

  let s2Parsed = parseS2Stats(s2Raw);
  if (!s2Parsed) {
    const retryRaw = await queryCdseStatistics(buildS2Payload(startDate, endDate, null), token);
    s2Parsed = parseS2Stats(retryRaw);
  }
  if (!s2Parsed) {
    const wideStart = isoDateDaysAgo(180);
    const wideRaw = await queryCdseStatistics(buildS2Payload(wideStart, endDate, null), token);
    s2Parsed = parseS2Stats(wideRaw);
  }
  if (!s2Parsed) {
    return {
      ok: false,
      status: 502,
      error: 'Copernicus CDSE returned zero cloud-free Sentinel-2 pixels for this coordinate.',
    };
  }

  const s1Parsed = parseS1Stats(s1Raw);
  const pools = estimatePoolsFromCopernicus({
    lat,
    lng,
    ndvi: s2Parsed.ndvi,
    evi: s2Parsed.evi,
    ndwi: s2Parsed.ndwi,
    vh: s1Parsed.vh,
  });

  const s2SceneIds = s2Products.map((p) => p?.Name).filter(Boolean);
  const s1SceneIds = s1Products.map((p) => p?.Name).filter(Boolean);
  const latestAcq = s2Products[0]?.ContentDate?.Start || null;
  const coveragePct = Math.round(s2Parsed.validPixelRatio * 100);
  const round = (value, digits) => (typeof value === 'number' ? Number(value.toFixed(digits)) : null);

  return {
    ok: true,
    status: 200,
    data: {
      lat: Number(lat.toFixed(5)),
      lng: Number(lng.toFixed(5)),
      ndvi: Number(s2Parsed.ndvi.toFixed(3)),
      evi: round(s2Parsed.evi, 3),
      ndwi: round(s2Parsed.ndwi, 3),
      estimated_biomass_mg_ha: Number(pools.biomassAgb.toFixed(2)),
      estimated_biomass_total_mg_ha: Number(pools.biomassTotal.toFixed(2)),
      estimated_carbon_tc_ha: Number(pools.carbonAgb.toFixed(2)),
      estimated_carbon_total_tc_ha: Number(pools.carbonTotal.toFixed(2)),
      carbon_agb_tc_ha: Number(pools.carbonAgb.toFixed(2)),
      carbon_bgb_tc_ha: Number(pools.carbonBgb.toFixed(2)),
      carbon_soc_tc_ha: Number(pools.carbonSoc.toFixed(2)),
      tonnes_co2e_ha: Number((pools.carbonTotal * 3.667).toFixed(2)),
      forest_stratum: pools.forestStratum,
      // No statistical confidence exists for this heuristic; report observed cloud-free coverage instead.
      confidence: null,
      confidence_label: `Uncalibrated estimate · ${coveragePct}% cloud-free coverage`,
      data_source: 'copernicus_cdse_live',
      pixel_extraction_mode: 'copernicus_cdse_sentinel_hub_statistics',
      eo_pixel_verified: true,
      gedi_tree_height_source: 'formula_estimate_not_gedi_l2b',
      average_tree_height_m: Number(pools.treeHeight.toFixed(2)),
      elevation_m: null,
      satellite_sources: `Copernicus CDSE Sentinel-2 L2A statistics (${s2SceneIds.length} catalogue scenes) & Sentinel-1 GRD (${s1SceneIds.length} catalogue scenes)`,
      s2_scene_ids: s2SceneIds,
      s1_scene_ids: s1SceneIds,
      latest_acquisition_date: latestAcq,
      valid_pixel_count: s2Parsed.validPixelCount,
      valid_pixel_ratio: s2Parsed.validPixelRatio,
      vv_db: s1Parsed.vv !== null ? Number(s1Parsed.vv.toFixed(2)) : null,
      vh_db: s1Parsed.vh !== null ? Number(s1Parsed.vh.toFixed(2)) : null,
      date_range: { start_date: startDate, end_date: endDate },
      model_used: 'copernicus_eo_allometry',
      model_version: 'cdse-live-1.0',
      model_trained_on: 'uncalibrated-heuristic-ipcc-tier1-defaults',
      is_verified: false,
      interval: null,
      matched_job_id: null,
    },
  };
}
