"""
Preparation of a product carbon footprint for one product, one facility and one period. Pure functions over plain numbers.

It is a foundation, not a certified footprint: no conformity with ISO 14067 is claimed and nobody has reviewed the result.
Facility emissions are shared out only by a rule with numbers and a source. A missing input gives NOT CALCULABLE with its
name and the reason, never a zero.
"""
import math

METHOD = "pcf-foundation/1"
RULES = ("metered", "mass", "pieces", "machine_hours", "revenue")
KINDS = ("material", "transport", "outsourced", "waste")


def calculate(data: dict) -> dict:
    """data.stages: facility stages share out ledger emissions (facility_kg is filled in by the service); the others are quantity x factor."""
    problems, rows, left_out = [], [], []
    bad = lambda code, field, **where: problems.append({"code": code, "field": field, **where})
    output = data.get("output_quantity")
    if not output or output <= 0:
        bad("OUTPUT_MISSING", "output_quantity")
    if not data.get("output_source"):
        bad("SOURCE_MISSING", "output_quantity")
    if not data.get("declared_unit"):
        bad("DECLARED_UNIT_MISSING", "declared_unit")
    boundary, stages = data.get("boundary"), data.get("stages") or []
    if not stages:
        bad("NO_STAGE", "stages")
    if boundary == "cradle_to_gate" and not any(s.get("kind") == "material" for s in stages):
        bad("MATERIAL_MISSING", "stages")
    for c in data.get("cut_offs") or []:
        if not c.get("reason"):
            bad("CUT_OFF_WITHOUT_REASON", "cut_offs", stage=c.get("what"))
    covered, seen, reconciliation = {}, set(), []
    for s in stages:
        at = {"stage": s.get("name")}
        if s.get("name") in seen:
            bad("STAGE_TWICE", "stages", **at)
        seen.add(s.get("name"))
        if s.get("kind") == "facility":
            for t in s.get("activity_types") or [None]:
                if t is None:
                    bad("ACTIVITY_MISSING", "activity_types", **at)
                elif t in covered:
                    bad("COUNTED_TWICE", "activity_types", **at, other=covered[t], activity=t)
                covered[t] = s.get("name")
            if s.get("facility_kg") is None:
                bad("NO_FACILITY_EMISSIONS", "facility_kg", **at)
            rule, a = s.get("rule"), s
            if rule not in RULES:
                bad("NO_ALLOCATION_RULE", "rule", **at)
                continue
            if rule == "revenue" and not s.get("justification"):
                bad("REVENUE_NOT_JUSTIFIED", "justification", **at)
            mine, total, others = a.get("product_amount"), a.get("facility_amount"), a.get("other_products")
            if mine is None or not total or total <= 0:
                bad("ALLOCATION_AMOUNT_MISSING", "facility_amount" if mine is not None else "product_amount", **at)
                continue
            if not s.get("allocation_source"):
                bad("SOURCE_MISSING", "allocation_source", **at)
            if mine < 0 or mine > total * (1 + 1e-9):
                bad("SHARE_ABOVE_ALL", "product_amount", **at)
                continue
            if others is not None:
                rest = sum(others)
                if abs(mine + rest - total) > 0.005 * total:
                    bad("PRODUCTS_DO_NOT_ADD_UP", "other_products", **at, found=mine + rest, total=total)
            if s.get("facility_kg") is not None:
                kg = s["facility_kg"] * mine / total
                rows.append({**at, "kind": "facility", "kg": kg, "share_pct": 100 * mine / total, "rule": rule, "uncertainty_pct": s.get("uncertainty_pct"), "evidence": "ledger"})
                reconciliation.append({**at, "facility_kg": s["facility_kg"], "product_kg": kg, "rest_kg": s["facility_kg"] - kg, "others_stated": others is not None})
        elif s.get("kind") in KINDS:
            q, f = s.get("quantity"), s.get("factor")
            if q is None or q < 0:
                bad("QUANTITY_MISSING", "quantity", **at)
            if not s.get("unit"):
                bad("UNIT_MISSING", "unit", **at)
            if f is None or f < 0:
                bad("FACTOR_MISSING", "factor", **at)
            if not s.get("factor_source"):
                bad("SOURCE_MISSING", "factor_source", **at)
            if s.get("factor_unit") and s.get("factor_unit") != f"kg CO2e/{s.get('unit')}":
                bad("UNIT_MISMATCH", "factor_unit", **at)
            if None not in (q, f) and q >= 0 and f >= 0:
                rows.append({**at, "kind": s["kind"], "kg": q * f, "uncertainty_pct": s.get("uncertainty_pct"),
                             "evidence": s.get("evidence") or "not_checked"})
        else:
            bad("STAGE_KIND_UNKNOWN", "kind", **at)
    for t in data.get("facility_types") or []:  # what the ledger holds for this facility and no stage takes
        if t not in covered:
            named = any(c.get("what") == t and c.get("reason") for c in data.get("cut_offs") or [])
            left_out.append({"activity": t, "documented": named})
            if not named:
                bad("ACTIVITY_NOT_COVERED", "stages", activity=t)
    done, total = not problems, sum(r["kg"] for r in rows)
    spread = [r["uncertainty_pct"] for r in rows if r["kg"]]
    uncertainty = {"status": "NOT_STATED"} if not spread or None in spread or not total else {
        "status": "STATED", "uncertainty_pct": math.sqrt(sum((r["kg"] * r["uncertainty_pct"] / 100) ** 2 for r in rows if r["kg"])) / total * 100}
    return {"method": METHOD, "status": "CALCULATED" if done else "NOT_CALCULABLE", "review": "NOT_REVIEWED_BY_A_PRACTITIONER", "problems": problems,
            "total_kg": total if done else None, "per_unit_kg": total / output if done else None, "declared_unit": data.get("declared_unit"),
            "rows": [{**r, "part_pct": 100 * r["kg"] / total if total else 0.0} for r in rows] if done else [],
            "reconciliation": reconciliation, "left_out": left_out, "cut_offs": data.get("cut_offs") or [], "uncertainty": uncertainty if done else None,
            "unchecked_kg": sum(r["kg"] for r in rows if r["evidence"] == "not_checked") if done else None}
