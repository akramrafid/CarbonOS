# 12 — Carbon Registry, Marketplace and Project Workflows

| Surface | Status | Phase 03 outcome |
| :--- | :--- | :--- |
| Carbon Registry `/platform/carbon-registry` | sandbox | Page notice: no external registry connection (`f0f7924`). Canopy height card relabelled "sample, not a LiDAR reading" (`9ca31cd`) |
| Offtake marketplace `/platform/marketplace` | sandbox | A demo purchase no longer marks a listing RETIRED; the payment step says no payment is taken and real card / mobile-wallet / OTP details must not be entered (`be52dd8`) |
| VM0047 export (Atlas) | server only | Exported only for a completed server analysis; a refused export downloads nothing (the local "bundle" rebuilt from screen figures was removed, `d49390e`); LiDAR named only when the run used GEDI (`9ca31cd`) |
| JCM monitoring form | server only | Canopy, model and soil methods come from the bundle's provenance; no default "chain intact" or "v2.1-calibrated" (`9ca31cd`); `test_dmrv_atlas_contract.py` |
| Satellite inset studio (demo) | demo | "Verified through GEDI … certified under … audit rating" replaced by an explicit illustrative-profile statement (`9ca31cd`) |

Verification of marketplace safety: no code path in the sandbox calls a payment provider, a registry API or a retirement
endpoint; the purchase is local state only. Django registry-bridge tests (`national_registry_bridge`, 23 tests) pass
locally after the JCM change (doc 19). No authoritative retirement, transfer, payment collection or production mutation
exists in these flows.
