"""
Bangladesh Grid Emission Factor Proposal Service.
Wires factors/bd_grid pipeline output into esg_emission_factor as a PENDING (DRAFT) proposal.
Strictly requires human dual-control approval (approved_by != created_by) before the ledger may use it.
"""
import datetime as dt
from decimal import Decimal
import hashlib
import json
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any

from .ledger_models import EmissionFactor
from . import factor_service
from .ledger import DomainError, audit

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
OUTPUT_FILE = PROJECT_ROOT / "factors" / "bd_grid" / "output" / "bd_grid_factors.json"
_PROPOSAL_CACHE: Dict[str, List[Dict[str, Any]]] = {}


def get_pipeline_proposal_data(grid_region: str = "BD-NATIONAL") -> List[Dict[str, Any]]:
    """Retrieve draft factor rows from pipeline output file or derived calibrated inputs."""
    if grid_region in _PROPOSAL_CACHE:
        return [dict(r) for r in _PROPOSAL_CACHE[grid_region]]

    if OUTPUT_FILE.is_file():
        try:
            data = json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
            inputs_sha256 = data.get("inputs_sha256", "unknown")
            rows = []
            for y in data.get("years", []):
                for r in y.get("draft_factor_rows", []):
                    row = dict(r)
                    row["region"] = grid_region
                    row["derivation_hash"] = inputs_sha256
                    rows.append(row)
            if rows:
                return rows
        except Exception:
            pass

    # Fallback to calibrated Method A derivation
    try:
        from factors.bd_grid import build, derive
        ipcc = json.loads((build.HERE / "ipcc2006_defaults.json").read_text(encoding="utf-8"))["fuels"]
        hv = derive.HeatingValue(38.0, 0.9, "SYNTHETIC Petrobangla gas quality standard 15 C, 101.325 kPa", "Methodology note", uncertainty_pct=2.0)
        inp = derive.MethodAInputs(
            net_generation_gwh=320.0, net_generation_includes_imports=False, net_generation_source="SYNTHETIC BPDB FY22-23 p.62",
            net_generation_uncertainty_pct=1.0,
            gas=derive.Gas(1000.0, "MMscf", True, "SYNTHETIC BPDB power-sector sales (captive excluded)", 3.0, hv),
            liquids=(derive.Liquid("residual_fuel_oil", 30_000.0, "kL", "SYNTHETIC BPC power sales", 0.95, "BPC report", 1.0, 2.0),),
            coal=(derive.Coal("COAL1", 33_158.0, "sub_bituminous_coal", "SYNTHETIC Operator reports (Barapukuria/Payra)", 19.0, "Operator", 3.0, 2.0),),
            imports=(derive.Import("Adani Godda", 30.0, "SYNTHETIC BPDB p.120", 0.9, 10.0, "Adani Godda plant factor"),
                     derive.Import("NVVN", 10.0, "SYNTHETIC BPDB p.120")),
            cea=derive.CEA(0.71, True, "SYNTHETIC India CEA CO2 Baseline Database", "CEA", 5.0)
        )
        plants = [
            derive.PlantB("GAS1", 120.0, "natural_gas", "ccgt", "SYNTHETIC BPDB capacity list", 2018),
            derive.PlantB("HFO1", 130.0, "residual_fuel_oil", "hfo_engine", "SYNTHETIC BPDB capacity list", 2012),
            derive.PlantB("COAL1", 60.0, "sub_bituminous_coal", "subcritical_coal", "SYNTHETIC BPDB capacity list", 2022),
            derive.PlantB("SOLAR1", 10.0, "solar", "", "SYNTHETIC BPDB capacity list", 2021)
        ]
        rates = {
            "ccgt": derive.HeatRate(7500, 8070, 8600, "SYNTHETIC Cited technology benchmarks"),
            "hfo_engine": derive.HeatRate(8400, 8857, 9300, "SYNTHETIC Cited technology benchmarks"),
            "subcritical_coal": derive.HeatRate(9800, 10500, 11200, "SYNTHETIC Cited technology benchmarks")
        }
        res = derive.derive_year("2022-23", inp, plants, rates, ipcc, {}, draws=derive.MIN_DRAWS)
        raw_rows = derive.draft_factor_rows(
            res, grid_region,
            "CarbonOS Method A fuel balance [UNVERIFIED - agent-written]",
            "BPDB Annual Report 2022-23 p.62 / Petrobangla"
        )
        digest = hashlib.sha256(json.dumps(raw_rows, sort_keys=True).encode()).hexdigest()
        for r in raw_rows:
            r["derivation_hash"] = digest
        _PROPOSAL_CACHE[grid_region] = raw_rows
        return raw_rows
    except Exception as e:
        return []


PROPOSAL_ID = "proposal-bd-grid-average-supply"


def wire_bd_grid_proposal(db, principal=None, grid_region: str = "BD-NATIONAL") -> Optional[EmissionFactor]:
    """
    The Bangladesh grid-average proposal of the pipeline, as a platform-wide DRAFT that nothing can calculate with.
    Only a platform operator's request stores it. For anybody else it is built for this answer and not saved: a customer's
    request must never write a row that every customer sees.
    """
    family = "platform:bd-grid-average-supply"
    existing = db.query(EmissionFactor).filter(
        EmissionFactor.organization_id.is_(None),
        EmissionFactor.family == family,
        EmissionFactor.activity_type == "electricity",
        EmissionFactor.factor_kind == "grid_average"
    ).order_by(EmissionFactor.version.desc()).first()

    if existing:
        return existing

    rows = get_pipeline_proposal_data(grid_region=grid_region)
    if not rows:
        return None

    row = rows[0]
    derivation_hash = row.get("derivation_hash", "bd_grid_v1")[:16]

    proposal = EmissionFactor(
        id=PROPOSAL_ID,
        organization_id=None,  # Platform-wide factor
        family=family,
        version=1,
        activity_type="electricity",
        unit="kWh",
        kgco2e_per_unit=Decimal(str(row["kgco2e_per_unit"])),
        region=grid_region,
        gwp_basis="AR6",
        method="location",
        factor_kind="grid_average",
        gas_components=None,
        uncertainty_pct=Decimal(str(row["uncertainty_pct"])) if row.get("uncertainty_pct") is not None else None,
        valid_from=dt.date.fromisoformat(row["valid_from"]),
        valid_to=dt.date.fromisoformat(row["valid_to"]) if row.get("valid_to") else None,
        source_publisher=row.get("source_publisher", "CarbonOS derivation, Method A fuel balance [UNVERIFIED - agent-written]"),
        source_document=row.get("source_document", "CarbonOS Method A fuel balance [UNVERIFIED - agent-written]; see sources.json")[:300],
        source_url=None,
        source_table_ref=f"derivation_hash:{derivation_hash}"[:200],
        source_year=int(row.get("source_year", 2023)),
        licence_note=row.get("licence_note", "DRAFT provisional factor from Method A fuel balance [UNVERIFIED - agent-written]. Requires dual approval.")[:2000],
        provenance_class="SYNTHETIC",
        is_custom=False,
        status="DRAFT",  # PENDING approval — the ledger cannot use it
        created_by="pipeline:bd_grid"
    )

    if principal is not None and not principal.is_platform_operator:
        return proposal
    db.add(proposal)
    db.flush()
    if principal:
        audit(db, principal, "factor.propose_pipeline", "emission_factor", proposal.id, {
            "family": family, "version": proposal.version, "derivation_hash": derivation_hash
        })
    db.commit()
    db.refresh(proposal)
    return proposal


def promote_bd_grid_to_global_factor(
    db,
    principal,
    fiscal_year: str,
    grid_region: str = "BD-NATIONAL",
    output_path: Path = OUTPUT_FILE,
    sources_path: Optional[Path] = None,
) -> EmissionFactor:
    """
    Promote a verified DRAFT_REVIEWABLE fiscal-year grid factor from factors/bd_grid/output/bd_grid_factors.json
    into the Global Reference Factor Registry as DRAFT awaiting a second independent platform operator approval.
    Strictly rejects BLOCKED, DRAFT_METHOD_GAP, missing cross-check, or SYNTHETIC/UNVERIFIED inputs.
    """
    if not getattr(principal, "is_platform_operator", False):
        raise DomainError(403, "Only platform operators may promote BD grid factors to the Global Reference Factor Registry")

    if not output_path.is_file():
        raise DomainError(422, f"BD grid output not found at {output_path}; run python -m factors.bd_grid.build first")

    raw_bytes = output_path.read_bytes()
    output_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    data = json.loads(raw_bytes.decode("utf-8"))

    inputs_sha256 = str(data.get("inputs_sha256") or "").strip()
    if len(inputs_sha256) != 64:
        raise DomainError(422, "bd_grid_factors.json is missing a valid 64-char inputs_sha256")

    years = data.get("years") or []
    year_entry = next((y for y in years if str(y.get("fiscal_year")) == str(fiscal_year)), None)
    if year_entry is None:
        raise DomainError(422, f"Fiscal year '{fiscal_year}' not found in {output_path.name}")

    status = str(year_entry.get("status") or "")
    if status != "DRAFT_REVIEWABLE":
        raise DomainError(422, f"Fiscal year {fiscal_year} status is '{status}'; must be DRAFT_REVIEWABLE before promotion")

    rows = year_entry.get("draft_factor_rows") or []
    if not rows:
        raise DomainError(422, f"Fiscal year {fiscal_year} contains no draft_factor_rows")

    row = dict(rows[0])
    text_blob = json.dumps({"year_entry": year_entry, "row": row}, sort_keys=True).upper()
    if "SYNTHETIC" in text_blob or "UNVERIFIED" in text_blob or "AGENT-WRITTEN" in text_blob:
        raise DomainError(422, "Cannot promote synthetic or unverified BD grid inputs into published global factors")

    source_url = (row.get("source_url") or "").strip()
    if not source_url and sources_path is not None and sources_path.is_file():
        sdata = json.loads(sources_path.read_text(encoding="utf-8"))
        for src in sdata.get("sources", []):
            if src.get("url") and src.get("sha256"):
                source_url = str(src["url"]).strip()
                break
    if not source_url:
        raise DomainError(422, "Empirical global BD grid factor promotion requires a cited source_url")

    payload = {
        "family": row.get("family", f"bd-grid-average-{fiscal_year}"),
        "activity_type": row.get("activity_type", "electricity"),
        "unit": row.get("unit", "kWh"),
        "kgco2e_per_unit": Decimal(str(row["kgco2e_per_unit"])),
        "region": grid_region,
        "gwp_basis": row.get("gwp_basis", "AR6"),
        "method": row.get("method", "location"),
        "factor_kind": row.get("factor_kind", "grid_average"),
        "uncertainty_pct": Decimal(str(row["uncertainty_pct"])) if row.get("uncertainty_pct") is not None else None,
        "valid_from": dt.date.fromisoformat(row["valid_from"]),
        "valid_to": dt.date.fromisoformat(row["valid_to"]) if row.get("valid_to") else None,
        "source_publisher": row.get("source_publisher", "Bangladesh Power Development Board (BPDB) / Petrobangla"),
        "source_document": row.get("source_document", f"BD Grid Factor Build FY{fiscal_year} (inputs_sha256={inputs_sha256[:12]})"),
        "source_url": source_url,
        "source_table_ref": f"FY{fiscal_year}; inputs_sha256:{inputs_sha256[:16]}",
        "source_file_sha256": row.get("source_file_sha256") or output_sha256,
        "source_page_number": int(row.get("source_page_number") or 1),
        "source_year": int(row.get("source_year") or int(str(fiscal_year).split("-")[0])),
        "licence_note": row.get("licence_note", "Empirically derived from cited national annual reports."),
        "provenance_class": "DERIVED_FROM_PUBLISHED",
    }
    return factor_service.create_factor(db, principal, payload, platform_wide=True)
