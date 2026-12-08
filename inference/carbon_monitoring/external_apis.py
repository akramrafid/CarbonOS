import os
import datetime
import threading
from concurrent.futures import ThreadPoolExecutor
import requests
import json
import time
from typing import Dict, List, Optional, Any

_S2_STATISTICS_EVALSCRIPT = """//VERSION=3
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
}"""

_S1_STATISTICS_EVALSCRIPT = """//VERSION=3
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
}"""


class CopernicusClient:
    """
    Client for Copernicus Data Space Ecosystem (CDSE) API.
    Supports OAuth2 authentication, OData product discovery, and Sentinel Hub
    Statistical API (10m Sentinel-2 L2A optical bands/indices + Sentinel-1 GRD SAR).
    """
    def __init__(self):
        self.username = os.getenv("COPERNICUS_USERNAME", "").strip()
        self.password = os.getenv("COPERNICUS_PASSWORD", "").strip()
        self.token_url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
        self.catalogue_url = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
        self.statistics_url = "https://sh.dataspace.copernicus.eu/api/v1/statistics"
        self.access_token = None
        self.token_expiry = 0
        self._auth_lock = threading.Lock()

    def is_configured(self) -> bool:
        if not self.username:
            self.username = os.getenv("COPERNICUS_USERNAME", "").strip()
        if not self.password:
            self.password = os.getenv("COPERNICUS_PASSWORD", "").strip()
        return bool(self.username and self.password)

    def authenticate(self) -> bool:
        """
        Retrieves or reuses a valid OAuth2 Access Token using username/password credentials.
        """
        with self._auth_lock:
            if self.access_token and time.time() < (self.token_expiry - 60):
                return True
            if not self.is_configured():
                print("[Copernicus API] Credentials missing. Skipping authentication.")
                return False

            try:
                payload = {
                    "client_id": "cdse-public",
                    "grant_type": "password",
                    "username": self.username,
                    "password": self.password
                }
                response = requests.post(self.token_url, data=payload, timeout=15)
                if response.status_code == 200:
                    result = response.json()
                    self.access_token = result.get("access_token")
                    self.token_expiry = time.time() + int(result.get("expires_in", 600))
                    print("[Copernicus API] Authenticated successfully.")
                    return True
                else:
                    print(f"[Copernicus API] Auth failed (status {response.status_code})")
                    return False
            except Exception as e:
                print(f"[Copernicus API] Auth exception: {e}")
                return False

    def search_products(self, bbox: List[float], start_date: str, end_date: str, platform: str = "Sentinel2") -> List[Dict]:
        """
        Searches CDSE catalogue for products overlapping a bounding box (min_lng, min_lat, max_lng, max_lat).
        """
        if platform not in {"Sentinel1", "Sentinel2"}:
            raise ValueError(f"Unsupported platform '{platform}'")
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            raise ValueError("bbox must be [min_lng, min_lat, max_lng, max_lat]")
        b0, b1, b2, b3 = (float(x) for x in bbox)
        datetime.date.fromisoformat(start_date)
        datetime.date.fromisoformat(end_date)

        s_date = f"{start_date}T00:00:00.000Z"
        e_date = f"{end_date}T23:59:59.999Z"
        wkt_polygon = f"POLYGON(({b0} {b1}, {b2} {b1}, {b2} {b3}, {b0} {b3}, {b0} {b1}))"

        collection = "SENTINEL-2" if platform == "Sentinel2" else "SENTINEL-1"
        product_clause = (
            " and Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/Value eq 'S2MSI2A')"
            if platform == "Sentinel2"
            else " and Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/Value eq 'IW_GRDH_1S')"
        )
        query_filter = (
            f"Collection/Name eq '{collection}' "
            f"and ContentDate/Start gt {s_date} and ContentDate/Start lt {e_date} "
            f"and OData.CSC.Intersects(area=geography'SRID=4326;{wkt_polygon}')"
            f"{product_clause}"
        )

        params = {
            "$filter": query_filter,
            "$top": 5,
            "$orderby": "ContentDate/Start desc"
        }

        try:
            response = requests.get(self.catalogue_url, params=params, timeout=15)
            if response.status_code == 200:
                results = response.json().get("value", [])
                print(f"[Copernicus API] Found {len(results)} raw {platform} products.")
                return results
            else:
                print(f"[Copernicus API] Search failed (status {response.status_code})")
                return []
        except Exception as e:
            print(f"[Copernicus API] Search exception: {e}")
            return []

    def _query_statistics(self, payload: Dict[str, Any], timeout: int = 20) -> Optional[Dict[str, Any]]:
        if not self.authenticate():
            return None
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        resp = requests.post(self.statistics_url, headers=headers, json=payload, timeout=timeout)
        if resp.status_code == 401:
            # Refresh once if token expired mid-flight
            self.access_token = None
            if not self.authenticate():
                return None
            headers["Authorization"] = f"Bearer {self.access_token}"
            resp = requests.post(self.statistics_url, headers=headers, json=payload, timeout=timeout)
        if resp.status_code == 200:
            return resp.json()
        print(f"[Copernicus API] Statistics request failed (status {resp.status_code}): {resp.text[:240]}")
        return None

    def fetch_patch_statistics(
        self,
        bbox: List[float],
        start_date: str,
        end_date: str,
        max_cloud_coverage: int = 40,
    ) -> Optional[Dict[str, Any]]:
        """
        Fetches real cloud-masked 10m Sentinel-2 L2A bands & spectral indices plus
        Sentinel-1 GRD VV/VH radar backscatter directly from Copernicus CDSE Statistical API,
        alongside real OData product scene IDs and acquisition timestamps.
        """
        if not self.authenticate():
            return None

        b0, b1, b2, b3 = (float(x) for x in bbox)
        span_x = max(0.0005, abs(b2 - b0))
        span_y = max(0.0005, abs(b3 - b1))
        # Keep resolution sharp (~10m) for pixel patches and bounded (<=128x128 samples) for large AOIs
        s2_resx = max(0.0001, span_x / 64.0)
        s2_resy = max(0.0001, span_y / 64.0)
        s1_resx = max(0.0002, span_x / 48.0)
        s1_resy = max(0.0002, span_y / 48.0)

        s_dt = datetime.date.fromisoformat(start_date)
        e_dt = datetime.date.fromisoformat(end_date)
        days = max(1, (e_dt - s_dt).days)
        agg_interval = f"P{days}D"
        time_range = {
            "from": f"{s_dt.isoformat()}T00:00:00Z",
            "to": f"{e_dt.isoformat()}T23:59:59Z",
        }

        def _fetch_s2(cloud_cap: Optional[int]):
            data_filter: Dict[str, Any] = {"mosaickingOrder": "leastCC"}
            if cloud_cap is not None:
                data_filter["maxCloudCoverage"] = cloud_cap
            return self._query_statistics({
                "input": {
                    "bounds": {"bbox": [b0, b1, b2, b3]},
                    "data": [{"type": "sentinel-2-l2a", "dataFilter": data_filter}],
                },
                "aggregation": {
                    "timeRange": time_range,
                    "aggregationInterval": {"of": agg_interval},
                    "evalscript": _S2_STATISTICS_EVALSCRIPT,
                    "resx": s2_resx,
                    "resy": s2_resy,
                },
            })

        def _fetch_s1():
            return self._query_statistics({
                "input": {
                    "bounds": {"bbox": [b0, b1, b2, b3]},
                    "data": [{"type": "sentinel-1-grd"}],
                },
                "aggregation": {
                    "timeRange": time_range,
                    "aggregationInterval": {"of": agg_interval},
                    "evalscript": _S1_STATISTICS_EVALSCRIPT,
                    "resx": s1_resx,
                    "resy": s1_resy,
                },
            })

        with ThreadPoolExecutor(max_workers=4) as pool:
            f_s2 = pool.submit(_fetch_s2, max_cloud_coverage)
            f_s1 = pool.submit(_fetch_s1)
            f_cat_s2 = pool.submit(self.search_products, [b0, b1, b2, b3], s_dt.isoformat(), e_dt.isoformat(), "Sentinel2")
            f_cat_s1 = pool.submit(self.search_products, [b0, b1, b2, b3], s_dt.isoformat(), e_dt.isoformat(), "Sentinel1")

            s2_json = f_s2.result()
            s1_json = f_s1.result()
            s2_products = f_cat_s2.result() or []
            s1_products = f_cat_s1.result() or []

        def _extract_s2_means(raw_json):
            if not raw_json or not raw_json.get("data"):
                return None
            outputs = raw_json["data"][0].get("outputs") or {}
            idx_bands = (outputs.get("indices") or {}).get("bands") or {}
            ref_bands = (outputs.get("bands") or {}).get("bands") or {}
            b0_stats = (idx_bands.get("B0") or {}).get("stats") or {}
            sample_count = int(b0_stats.get("sampleCount") or 0)
            no_data_count = int(b0_stats.get("noDataCount") or 0)
            valid_count = max(0, sample_count - no_data_count)
            mean_ndvi = b0_stats.get("mean")
            if valid_count == 0 or mean_ndvi is None or str(mean_ndvi) == "NaN":
                return None

            def _mean(band_dict, key, default=0.0):
                val = ((band_dict.get(key) or {}).get("stats") or {}).get("mean")
                if val is None or str(val) == "NaN":
                    return default
                return float(val)

            return {
                "ndvi": _mean(idx_bands, "B0"),
                "evi": _mean(idx_bands, "B1"),
                "ndwi": _mean(idx_bands, "B2"),
                "savi": _mean(idx_bands, "B3"),
                "ndbi": _mean(idx_bands, "B4"),
                "bands": {
                    "B2_blue": round(_mean(ref_bands, "B0", 0.04), 5),
                    "B3_green": round(_mean(ref_bands, "B1", 0.06), 5),
                    "B4_red": round(_mean(ref_bands, "B2", 0.04), 5),
                    "B5_re1": round(_mean(ref_bands, "B3", 0.09), 5),
                    "B6_re2": round(_mean(ref_bands, "B4", 0.22), 5),
                    "B7_re3": round(_mean(ref_bands, "B5", 0.26), 5),
                    "B8_nir": round(_mean(ref_bands, "B6", 0.30), 5),
                    "B8A_nir2": round(_mean(ref_bands, "B7", 0.31), 5),
                    "B11_swir1": round(_mean(ref_bands, "B8", 0.14), 5),
                    "B12_swir2": round(_mean(ref_bands, "B9", 0.07), 5),
                },
                "sample_count": sample_count,
                "valid_pixel_count": valid_count,
                "valid_pixel_ratio": round(valid_count / max(1, sample_count), 3),
                "ndvi_stdev": round(float(b0_stats.get("stDev") or 0.0), 4),
            }

        s2_parsed = _extract_s2_means(s2_json)
        if s2_parsed is None:
            # Retry once without scene cloud cap (SCL pixel mask still filters clouds)
            s2_parsed = _extract_s2_means(_fetch_s2(None))
        if s2_parsed is None:
            return None

        # Parse Sentinel-1 GRD VV/VH backscatter if available
        s1_vv = None
        s1_vh = None
        s1_extracted = False
        if s1_json and s1_json.get("data"):
            sar_bands = ((s1_json["data"][0].get("outputs") or {}).get("sar") or {}).get("bands") or {}
            vv_stats = (sar_bands.get("B0") or {}).get("stats") or {}
            vh_stats = (sar_bands.get("B1") or {}).get("stats") or {}
            vv_valid = max(0, int(vv_stats.get("sampleCount") or 0) - int(vv_stats.get("noDataCount") or 0))
            if vv_valid > 0 and vv_stats.get("mean") is not None and vh_stats.get("mean") is not None:
                s1_vv = float(vv_stats["mean"])
                s1_vh = float(vh_stats["mean"])
                s1_extracted = True

        s2_scene_ids = [p.get("Name") for p in s2_products if p.get("Name")]
        s1_scene_ids = [p.get("Name") for p in s1_products if p.get("Name")]
        latest_acq = None
        if s2_products:
            latest_acq = (s2_products[0].get("ContentDate") or {}).get("Start")

        return {
            **s2_parsed,
            "s1_extracted": s1_extracted,
            "vv": s1_vv,
            "vh": s1_vh,
            "s2_scene_ids": s2_scene_ids,
            "s1_scene_ids": s1_scene_ids,
            "latest_acquisition_date": latest_acq,
        }

    def download_product(self, product_id: str, output_path: str) -> bool:
        """
        Downloads a product file by ID using OData stream endpoint.
        """
        import uuid as _uuid
        try:
            validated_id = str(_uuid.UUID(str(product_id).strip()))
        except ValueError:
            raise ValueError(f"Invalid Copernicus product_id UUID: {product_id}")

        if not self.access_token:
            if not self.authenticate():
                return False
                
        download_url = f"https://zipper.dataspace.copernicus.eu/odata/v1/Products({validated_id})/$value"
        headers = {"Authorization": f"Bearer {self.access_token}"}

        try:
            print(f"[Copernicus API] Ingesting product {product_id}...")
            with requests.get(download_url, headers=headers, stream=True, timeout=60) as r:
                if r.status_code == 200:
                    with open(output_path, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=8192):
                            f.write(chunk)
                    print(f"[Copernicus API] Product downloaded to {output_path}")
                    return True
                else:
                    print(f"[Copernicus API] Download failed (status {r.status_code})")
                    return False
        except Exception as e:
            print(f"[Copernicus API] Download exception: {e}")
            return False


from urllib.parse import urlparse


def _is_trusted_earthdata_url(url: str) -> bool:
    parsed = urlparse(url or "")
    if parsed.scheme != "https":
        return False
    hostname = (parsed.hostname or "").lower()
    return (
        hostname == "earthdata.nasa.gov"
        or hostname.endswith(".earthdata.nasa.gov")
        or hostname == "earthdatacloud.nasa.gov"
        or hostname.endswith(".earthdatacloud.nasa.gov")
    )


class EarthdataAuthSession(requests.Session):
    """
    Custom requests session preserving authentication across NASA Earthdata domain redirects.
    Standard requests.Session drops the Authorization header when redirected cross-domain
    (e.g., from data.lpdaac.earthdatacloud.nasa.gov to urs.earthdata.nasa.gov).
    """
    def rebuild_auth(self, prepared_request, response):
        # [COMMENTED OUT FOR PERSONAL REFERENCE — suffix without leading dot matched lookalike domains like badearthdata.nasa.gov]
        # hostname = urlparse(prepared_request.url).hostname
        # if hostname and (hostname.endswith("earthdata.nasa.gov") or hostname.endswith("earthdatacloud.nasa.gov")):
        if _is_trusted_earthdata_url(prepared_request.url):
            prepared_request.prepare_auth(self.auth)
        elif "Authorization" in prepared_request.headers:
            del prepared_request.headers["Authorization"]


class EarthdataClient:
    """
    Client for NASA Earthdata API.
    Used to query Landsat collections and GEDI LiDAR footprint parameters.
    """
    def __init__(self):
        self.username = os.getenv("EARTHDATA_USERNAME", "")
        self.password = os.getenv("EARTHDATA_PASSWORD", "")
        self.cmr_search_url = "https://cmr.earthdata.nasa.gov/search/granules.json"

    def search_gedi_lidar(self, bbox: List[float], start_date: str, end_date: str) -> List[Dict]:
        """
        Queries NASA's Common Metadata Repository (CMR) for GEDI L2B canopy height footprints.
        bbox: [min_lng, min_lat, max_lng, max_lat]
        """
        # Concept ID for GEDI L2B: C1516160100-LPDAAC_ECS (or general query by shortname)
        params = {
            "short_name": "GEDI02_B",
            "temporal": f"{start_date}T00:00:00Z,{end_date}T23:59:59Z",
            "bounding_box": f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}",
            "page_size": 10
        }

        try:
            headers = {"Accept": "application/json"}
            response = requests.get(self.cmr_search_url, params=params, headers=headers, timeout=15)
            if response.status_code == 200:
                entries = response.json().get("feed", {}).get("entry", [])
                print(f"[NASA Earthdata] Found {len(entries)} GEDI LiDAR granules.")
                return entries
            else:
                print(f"[NASA Earthdata] CMR query failed: {response.text}")
                return []
        except Exception as e:
            print(f"[NASA Earthdata] CMR query exception: {e}")
            return []

    def download_hdf5_data(self, download_url: str, output_path: str) -> bool:
        """
        Downloads NASA HDF5/GeoTIFF files using Earthdata credentials.
        """
        if not _is_trusted_earthdata_url(download_url):
            print("[NASA Earthdata] Refusing untrusted or non-HTTPS download URL.")
            return False
        if not self.username or not self.password:
            print("[NASA Earthdata] Credentials missing. Cannot download secure datasets.")
            return False

        try:
            session = EarthdataAuthSession()
            session.auth = (self.username, self.password)
            
            print(f"[NASA Earthdata] downloading dataset from {download_url}...")
            with session.get(download_url, stream=True, timeout=60) as r:
                if r.status_code in [200, 206]:
                    with open(output_path, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=8192):
                            f.write(chunk)
                    print(f"[NASA Earthdata] Dataset written to {output_path}")
                    return True
                else:
                    print(f"[NASA Earthdata] Download failed: status {r.status_code}")
                    return False
        except Exception as e:
            print(f"[NASA Earthdata] Download exception: {e}")
            return False

