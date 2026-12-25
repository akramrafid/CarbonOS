"""P00 reproduction: the dMRV baseline treats a standing stock as additional carbon.

The estimator can retrain and overwrite tracked model files on a scikit-learn version change, so copy `inference/`
to a scratch directory first and pass that directory:
    cp -R inference /tmp/scratch/inference && python .../mrv_defects.py /tmp/scratch
"""
import json
import os
import sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
os.chdir(sys.argv[1])
os.environ.update(DATABASE_URL="sqlite:///./mrv.sqlite3", SATELLITE_FORCE_SIMULATION="true")
sys.path.insert(0, "inference")
from carbon_monitoring.baseline import run_dynamic_baseline_assessment  # noqa: E402
from carbon_monitoring.estimator import CarbonEstimator  # noqa: E402

est = CarbonEstimator()
for name, lat, lng, ndvi, stratum in (("Sundarbans", 22.0, 89.5, .78, "SUNDARBANS_MANGROVE"),
                                      ("Chittagong Hill Tracts", 22.2, 92.2, .80, "TROPICAL_MOIST_FOREST"),
                                      ("North-west farmland", 24.5, 89.2, .55, "COASTAL_AGROFORESTRY")):
    r = est.estimate_carbon_stock({"average_ndvi": ndvi, "average_evi": ndvi * .64, "average_ndwi": -.3}, lat=lat, lng=lng)
    d = .01
    ring = [[lng, lat], [lng + d, lat], [lng + d, lat + d], [lng, lat + d], [lng, lat]]
    b = run_dynamic_baseline_assessment("demo", json.dumps({"type": "Polygon", "coordinates": [ring]}), 100.0,
                                        r["estimated_carbon_per_ha"], stratum=stratum)
    print(f"{name}: stock {r['estimated_carbon_per_ha']} tC/ha (soil {r['carbon_soc_tc_ha']}), simulated counterfactual "
          f"{b['counterfactual_carbon_tc_ha']} -> 'net creditable' {b['net_creditable_tco2e'] / 100:.0f} tCO2e/ha, "
          f"leakage {b['leakage_deduction_tco2e']}, baseline {b['baseline_data_origin']}")
