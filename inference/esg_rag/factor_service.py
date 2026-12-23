"""
Emission factor governance: DRAFT -> APPROVED or REJECTED (second person) -> SUPERSEDED or RETIRED (two people).

A decided version never changes; a change is a new version in the same family. Locked reports keep the version they were
calculated with, whatever happens to it later. `impact` shows what an approval or a retirement would do to the open
periods before anybody decides.
"""
import datetime as dt
import json
import os
from decimal import Decimal
from types import SimpleNamespace
from typing import Optional

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from . import accounting, gwp
from .ledger import (DomainError, _assert_independent_reviewer, _compute, _dec, _fresh, _jsonable, _need, _now, _serialize,
                     _validate_sha256, audit, row_dict, visible_factors)
from .ledger_models import (ActivityRecord, CalculationLine, CalculationRun, EmissionFactor, ReportingPeriod,
                            ReportSnapshot, Scope3Record)

# What makes two versions the same factor. The unit may change (m3 to GJ); then the older version is not superseded.
FAMILY_KEYS = ("activity_type", "region", "method", "factor_kind")


def _check_factor_kind(data):
    """Same rule as accounting.factor_kind_error and the ck_esg_factor_* constraints, as a clear 422."""
    kind = data.get("factor_kind")
    if kind in accounting.MARGIN_FACTOR_KINDS and data["method"] in ("location", "market"):
        raise DomainError(422, "A combined-margin factor is a CDM project-baseline metric, not a grid average; "
                               "it cannot be used for Scope 2. Location-based Scope 2 needs the grid average rate.")
    allowed = accounting.allowed_factor_kinds(data["activity_type"], data["method"])
    if kind not in allowed:
        names = ", ".join(k for k in allowed if k) or "none (leave empty)"
        raise DomainError(422, f"factor_kind for {data['activity_type']}/{data['method']} must be: {names}")


def _factor_values(data):
    """A gas-level factor's CO2e per unit is computed here from its gases and GWP basis, never typed in."""
    gases = data.get("gas_components")
    if not gases and data["activity_type"] in accounting.BIOMASS_TYPES:
        raise DomainError(422, "Biomass factors must be gas-level so biogenic CO2 stays outside the scopes")
    if not gases:
        if data.get("kgco2e_per_unit") is None:
            raise DomainError(422, "Give kgco2e_per_unit or gas_components")
        return data
    if data["gwp_basis"] not in gwp.GWP100:
        raise DomainError(422, f"Gas-level factors need a supported GWP basis: {', '.join(sorted(gwp.GWP100))}")
    comps = tuple(accounting.GasComponent(g["gas"], Decimal(str(g["kg_per_unit"])), _dec(g.get("uncertainty_pct")))
                  for g in gases)
    if len({c.gas for c in comps}) != len(comps):
        raise DomainError(422, "Each gas may appear once")
    computed = accounting.gas_factor_co2e(comps, data["gwp_basis"])
    given = data.get("kgco2e_per_unit")
    if given is not None and abs(Decimal(str(given)) - computed) > Decimal("0.000001"):
        raise DomainError(422, f"kgco2e_per_unit {given} does not match the gas components "
                               f"({computed} at {data['gwp_basis']})")
    return {**data, "kgco2e_per_unit": computed, "gas_components": _jsonable(gases)}


def _check_scope3_kind(data):
    from .scope3 import CAT3_NEEDS
    kind = data.get("factor_kind")
    if kind == "scope3_activity":
        return
    allowed = CAT3_NEEDS.get(data["activity_type"], ())
    if kind not in allowed:
        raise DomainError(422, f"factor_kind for {data['activity_type']}/scope3 must be: {', '.join(allowed)}")


def _correlations(db, principal, family, stated):
    """Correlation is a claim about two factors' errors. It needs a reason, and it is approved with the factor."""
    out = []
    for c in stated or []:
        own = f"{principal.organization_id}:{c['family']}"
        names = {f.family for f in visible_factors(db, principal).filter(EmissionFactor.family.in_((c["family"], own)))}
        if not names:
            raise DomainError(422, f"Correlation: there is no factor family '{c['family']}'")
        other = own if own in names else c["family"]
        if other == family:
            raise DomainError(422, "A factor always shares its error with itself; name another family")
        if other in {o["family"] for o in out}:
            raise DomainError(422, f"Correlation with '{c['family']}' is stated twice")
        if not Decimal(0) <= Decimal(str(c["r"])) <= Decimal(1):
            raise DomainError(422, "A correlation is between 0 and 1")
        if not (c.get("reason") or "").strip():
            raise DomainError(422, "State why the two factors share an error")
        out.append({"family": other, "r": str(c["r"]), "reason": c["reason"].strip()})
    return out or None


def create_factor(db, principal, data, platform_wide=False):
    """New DRAFT factor version. Organization factors are custom; global reference factors need an operator."""
    if platform_wide:
        if not principal.is_platform_operator:
            raise DomainError(403, "Only platform operators may create platform-wide factors")
        org_id, family = None, f"platform:{data['family']}"
    else:
        _need(principal, "admin")
        org_id, family = principal.organization_id, f"{principal.organization_id}:{data['family']}"
    scope3_activity = data["method"] == "scope3" and data.get("factor_kind") == "scope3_activity"
    if scope3_activity != (data["activity_type"] == "scope3_activity"):
        raise DomainError(422, "A factor for Scope 3 records has activity type, method and kind scope3_activity / scope3 / "
                               "scope3_activity")
    if not scope3_activity and data["activity_type"] not in accounting.ACTIVITY_TYPES:
        raise DomainError(422, "Factors apply to inventory activity types only")
    if data.get("valid_to") and data["valid_to"] < data["valid_from"]:
        raise DomainError(422, "valid_to must be on or after valid_from")
    if data["activity_type"] == "refrigerant":
        raise DomainError(422, "Refrigerant GWPs are pinned by the methodology (IPCC AR6/AR5); no factor is entered")
    units = None if scope3_activity else (accounting.canonical_unit(data["activity_type"]), accounting.ENERGY_BASIS_UNITS.get(data["activity_type"]))
    if units and data["unit"] not in units:
        raise DomainError(422, f"Factor unit must be kgCO2e per {' or per '.join(u for u in units if u)}")
    # Natural gas outside TEST must be on an energy basis (GJ)
    provenance = str(data.get("provenance_class") or "").upper()
    if data["activity_type"] == "natural_gas" and data["unit"] in ("m3", "cft"):
        if provenance != "TEST":
            raise DomainError(422, "Natural gas emission factors must use an energy basis (GJ) outside TEST fixtures.")
    if data["method"] == "scope3":
        _check_scope3_kind(data)
    else:
        scope = accounting.ACTIVITY_TYPES[data["activity_type"]][0]
        if (scope == "1") != (data["method"] == "direct"):
            raise DomainError(422, "Scope 1 factors use method 'direct'; Scope 2 factors use 'location' or 'market'")
        _check_factor_kind(data)

    # Optional strict mode: reference grid & residual-mix factors live only in the Global Reference Factor Registry.
    if not platform_wide and os.getenv("ESG_STRICT_GLOBAL_REFERENCE_FACTORS", "").lower() == "true":
        if provenance != "TEST" and (
            data["method"] == "location"
            or (data["method"] == "market" and data.get("factor_kind") == "residual_mix")
        ):
            raise DomainError(
                403,
                "Reference grid and residual-mix factors must be managed in the Global Reference Factor Registry by platform operators",
            )

    data = _factor_values(dict(data))
    sha256_pin = _validate_sha256(data.get("source_file_sha256"))
    page_num = data.get("source_page_number")
    if page_num is not None and int(page_num) < 1:
        raise DomainError(422, "source_page_number must be >= 1")
    data["source_file_sha256"] = sha256_pin
    data["source_page_number"] = int(page_num) if page_num is not None else None

    # Structural provenance validation: decide on structural provenance_class or synthetic input labeling
    declared_provenance = str(data.get("provenance_class") or "").upper()
    inputs_to_check = [
        declared_provenance,
        str(data.get("source_publisher") or ""),
        str(data.get("source_document") or ""),
        str(data.get("notes") or ""),
        str(data.get("family") or "")
    ]
    for inp in data.get("source_inputs") or []:
        inputs_to_check.append(str(inp))

    has_synthetic_input = any("SYNTHETIC" in s.upper() for s in inputs_to_check)

    if declared_provenance == "TEST":
        provenance = "TEST"
    elif has_synthetic_input:
        provenance = "SYNTHETIC"
    elif declared_provenance in ("PUBLISHED", "DERIVED_FROM_PUBLISHED"):
        provenance = declared_provenance
    else:
        provenance = "PUBLISHED"
    data["provenance_class"] = provenance

    if platform_wide and provenance in ("PUBLISHED", "DERIVED_FROM_PUBLISHED"):
        if not data.get("source_file_sha256") or data.get("source_page_number") is None or not (data.get("source_url") or "").strip():
            raise DomainError(
                422,
                "Global published reference factors require source_file_sha256, source_page_number (>= 1), and source_url",
            )

    _serialize(db, principal)
    latest = db.query(EmissionFactor).filter(EmissionFactor.family == family).order_by(EmissionFactor.version.desc()).first()
    changed = [k for k in FAMILY_KEYS if latest and getattr(latest, k) != data.get(k)]
    if changed:
        raise DomainError(422, f"A new version keeps the {', '.join(changed)} of its family; use another family name")
    data["correlations"] = _correlations(db, principal, family, data.get("correlations"))
    payload = {k: v for k, v in data.items() if k != "family"}
    factor = EmissionFactor(organization_id=org_id, family=family, version=(latest.version + 1) if latest else 1,
                            is_custom=not platform_wide, status="DRAFT", created_by=principal.sub, **payload)
    db.add(factor)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise DomainError(409, f"Factor version already exists for {family}")
    audit(db, principal, "factor.create", "emission_factor", factor.id, {**data, "family": family, "version": factor.version})
    db.commit()
    return factor


def _governed(db, principal, factor_id):
    """The factor as it is now, for a person who may decide about it."""
    f = visible_factors(db, principal).filter(EmissionFactor.id == factor_id).first()
    if f is None:
        raise DomainError(404, "EmissionFactor not found")
    if f.organization_id is None and not principal.is_platform_operator:
        raise DomainError(403, "Only platform operators may decide about platform-wide factors")
    if f.organization_id is not None:
        _need(principal, "admin")
    _serialize(db, principal)
    return _fresh(db, f)


def _move(db, principal, f, status, action, data=None, **values):
    """One step of the lifecycle. The status is part of the WHERE clause, so of two simultaneous decisions one wins."""
    n = db.execute(update(EmissionFactor).where(EmissionFactor.id == f.id, EmissionFactor.status == f.status)
                   .values(status=status, **values)).rowcount
    if n != 1:
        db.rollback()
        raise DomainError(409, "Somebody else has just decided about this factor; load it again")
    audit(db, principal, action, "emission_factor", f.id, data)


def _covers(new, old):
    """`new` is a later version of the same factor and leaves `old` no date of its own."""
    return (new.family == old.family and new.version > old.version and new.unit == old.unit and new.gwp_basis == old.gwp_basis
            and all(getattr(new, k) == getattr(old, k) for k in FAMILY_KEYS) and new.valid_from <= old.valid_from
            and (new.valid_to is None or (old.valid_to is not None and old.valid_to <= new.valid_to)))


def _replaced_by(f, rows):
    """Approved older versions that the new one covers completely. Others stay approved for the dates it leaves out."""
    return [o for o in rows if o.status == "APPROVED" and _covers(f, o)]


def approve_factor(db, principal, factor_id, comment=None):
    f = _governed(db, principal, factor_id)
    if f.provenance_class == "SYNTHETIC":
        raise DomainError(422, "Synthetic factors cannot be approved into the audit ledger")
    _assert_independent_reviewer(db, principal, f.created_by, noun="factor", check_org_lineage=f.organization_id is not None)
    if f.status != "DRAFT":
        raise DomainError(409, "Only DRAFT factors can be approved")
    family = db.query(EmissionFactor).filter(EmissionFactor.family == f.family).all()
    newer = next((o for o in family if o.status in ("APPROVED", "RETIRED") and _covers(o, f)), None)
    if newer:  # it would show as approved and never be used
        raise DomainError(409, f"Version {newer.version} already replaces this draft for all its dates; enter a new version")
    old = _replaced_by(f, family)
    _move(db, principal, f, "APPROVED", "factor.approve", {"supersedes": [o.id for o in old], "comment": comment},
          approved_by=principal.sub, approved_at=_now(), reviewed_by=principal.sub, review_comment=comment)
    for o in old:
        _move(db, principal, o, "SUPERSEDED", "factor.supersede", {"superseded_by": f.id}, superseded_by_id=f.id)
    db.commit()
    db.refresh(f)
    return f


def reject_factor(db, principal, factor_id, comment):
    f = _governed(db, principal, factor_id)
    _assert_independent_reviewer(db, principal, f.created_by, noun="factor", check_org_lineage=f.organization_id is not None)
    if not (comment or "").strip():
        raise DomainError(422, "Say why the factor is rejected")
    if f.status != "DRAFT":
        raise DomainError(409, "Only DRAFT factors can be rejected")
    _move(db, principal, f, "REJECTED", "factor.reject", {"comment": comment}, reviewed_by=principal.sub, review_comment=comment)
    db.commit()
    db.refresh(f)
    return f


def request_retirement(db, principal, factor_id, reason):
    f = _governed(db, principal, factor_id)
    if f.status not in ("APPROVED", "SUPERSEDED"):
        raise DomainError(409, f"A {f.status} factor is not in use and cannot be retired")
    if f.retire_requested_by:
        raise DomainError(409, "Retirement of this factor is already requested")
    _move(db, principal, f, f.status, "factor.retire_request", {"reason": reason}, retire_requested_by=principal.sub,
          retire_requested_at=_now(), retire_reason=reason)
    db.commit()
    db.refresh(f)
    return f


def decide_retirement(db, principal, factor_id, approve, comment=None):
    f = _governed(db, principal, factor_id)
    if not f.retire_requested_by or f.status == "RETIRED":
        raise DomainError(409, "No retirement request is waiting for this factor")
    _assert_independent_reviewer(db, principal, f.retire_requested_by, noun="retirement request",
                                 check_org_lineage=f.organization_id is not None)
    if approve:
        _move(db, principal, f, "RETIRED", "factor.retire", {"reason": f.retire_reason, "comment": comment},
              retired_by=principal.sub, retired_at=_now())
    else:
        _move(db, principal, f, f.status, "factor.retire_refuse", {"reason": f.retire_reason, "comment": comment},
              retire_requested_by=None, retire_requested_at=None, retire_reason=None)
    db.commit()
    db.refresh(f)
    return f


def where_used(db, principal, factor_id):
    """Everything in this organization that rests on the factor. Other organizations' use of a shared factor is not shown."""
    f = visible_factors(db, principal).filter(EmissionFactor.id == factor_id).first()
    if f is None:
        raise DomainError(404, "EmissionFactor not found")
    org = principal.organization_id
    runs = {r for r, in db.query(CalculationLine.run_id).filter(CalculationLine.organization_id == org,
                                                               CalculationLine.factor_id == f.id).distinct()}
    if f.method == "scope3":  # these lines are stored inside the run
        runs |= {i for i, s in db.query(CalculationRun.id, CalculationRun.scope3).filter(CalculationRun.organization_id == org)
                 if any(l["factor_id"] == f.id for l in (s or {}).get("lines", ()))}
    snaps = [s for s in db.query(ReportSnapshot).filter(ReportSnapshot.organization_id == org).order_by(ReportSnapshot.created_at)
             if s.calculation_run_id in runs]
    names = dict(db.query(ReportingPeriod.id, ReportingPeriod.name).filter(ReportingPeriod.organization_id == org))
    live = ("DRAFT", "SUBMITTED", "APPROVED")
    chosen = db.query(ActivityRecord.id).filter(ActivityRecord.organization_id == org, ActivityRecord.status.in_(live),
                                                (ActivityRecord.factor_id == f.id) | (ActivityRecord.market_factor_id == f.id))
    records = db.query(Scope3Record.id).filter(Scope3Record.organization_id == org, Scope3Record.status.in_(live),
                                               Scope3Record.factor_id == f.id)
    return {"factor_id": f.id, "family": f.family, "version": f.version, "status": f.status,
            "calculation_runs": len(runs),
            "locked_reports": [{"snapshot_id": s.id, "period_id": s.period_id, "period": names.get(s.period_id),
                                "revision": s.revision} for s in snaps],
            "activities_that_name_it": [i for i, in chosen], "scope3_records_that_name_it": [i for i, in records]}


def impact(db, principal, factor_id, action):
    """What approving or retiring this factor would do. Calculates every open period twice and writes nothing."""
    used = where_used(db, principal, factor_id)
    f = visible_factors(db, principal).filter(EmissionFactor.id == factor_id).first()
    if (action == "approve") != (f.status == "DRAFT") or f.status in ("REJECTED", "RETIRED"):
        raise DomainError(409, f"A {f.status} factor cannot be {action}d")
    rows = visible_factors(db, principal).filter(EmissionFactor.status.in_(("APPROVED", "RETIRED"))).order_by(EmissionFactor.id).all()
    gone = {f.id} | ({o.id for o in _replaced_by(f, rows)} if action == "approve" else set())
    after = SimpleNamespace(**{**row_dict(f), "status": "APPROVED" if action == "approve" else "RETIRED"})
    changed = sorted([r for r in rows if r.id not in gone] + [after], key=lambda r: r.id)
    figures = lambda c: {"scope1_t": c["result"].scope1_kg, "scope2_location_t": c["result"].scope2_location_kg,
                         "scope2_market_t": c["result"].scope2_market_kg, "scope3_t": c["scope3"]["total_kg"]}
    tonnes = lambda d: {k: None if v is None else str(accounting.to_tonnes(v)) for k, v in d.items()}
    key = lambda e: (e["code"], e.get("activity_id") or e.get("record_id") or e.get("factor_id"))
    periods = []
    for p in db.query(ReportingPeriod).filter(ReportingPeriod.organization_id == principal.organization_id,
                                              ReportingPeriod.status == "OPEN").order_by(ReportingPeriod.start_date).all():
        now, then = _compute(db, principal, p, rows), _compute(db, principal, p, changed)
        known = {key(e) for e in now["exceptions"]}
        new = [e for e in then["exceptions"] if e["blocking"] and key(e) not in known]
        a, b = figures(now), figures(then)
        periods.append({"period_id": p.id, "period": p.name, "changes": a != b or bool(new), "before": tonnes(a),
                        "after": tonnes(b), "blocking_before": now["blocking"], "blocking_after": then["blocking"],
                        "new_blocking_issues": _jsonable(new[:50]), "new_blocking_count": len(new)})
    return {"factor_id": f.id, "family": f.family, "version": f.version, "action": action,
            "supersedes": sorted(gone - {f.id}), "open_periods": periods,
            # A locked report is stored text: nothing that happens to a factor changes it.
            "locked_reports_unchanged": used["locked_reports"],
            "locked_reports_to_consider": len(used["locked_reports"]) if action == "retire" else 0}


def load_published_factor(db, principal, *, family: str, activity_type: str, unit: str,
                          kgco2e_per_unit: Decimal, region: str, source_publisher: str,
                          source_document: str, source_year: int, source_page: str,
                          source_url: Optional[str] = None, gwp_basis: str = "AR6",
                          valid_from: Optional[dt.date] = None, valid_to: Optional[dt.date] = None,
                          method: Optional[str] = None, factor_kind: Optional[str] = None,
                          platform_wide: bool = False,
                          source_file_sha256: Optional[str] = None,
                          source_page_number: Optional[int] = None):
    """Load a factor directly from a named published source without guessing values.
    Creates a DRAFT factor with provenance_class='PUBLISHED' awaiting dual-control approval."""
    if method is None:
        scope = accounting.ACTIVITY_TYPES.get(activity_type, ("1",))[0]
        method = "location" if scope == "2" else "direct"
    if factor_kind is None and activity_type == "electricity" and method == "location":
        factor_kind = "grid_average"
    payload = {
        "family": family,
        "activity_type": activity_type,
        "unit": unit,
        "kgco2e_per_unit": Decimal(str(kgco2e_per_unit)),
        "region": region,
        "gwp_basis": gwp_basis,
        "method": method,
        "factor_kind": factor_kind,
        "valid_from": valid_from or dt.date(source_year, 1, 1),
        "valid_to": valid_to,
        "source_publisher": source_publisher,
        "source_document": source_document,
        "source_year": source_year,
        "source_table_ref": f"Page {source_page}" if not str(source_page).startswith("Page") else str(source_page),
        "source_url": source_url,
        "source_file_sha256": source_file_sha256,
        "source_page_number": source_page_number,
        "provenance_class": "PUBLISHED"
    }
    return create_factor(db, principal, payload, platform_wide=platform_wide)
