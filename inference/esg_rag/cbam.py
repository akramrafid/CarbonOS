"""
Embedded emissions of CBAM goods from installation data. Pure functions over plain numbers.

Regulation (EU) 2023/956 as amended (scope: Annexes I to III) and Implementing Regulation (EU) 2025/2547 (method: Articles 4
to 15, Annex III equations 41, 55 to 66). Default values are those of Implementing Regulation (EU) 2026/1740.

What it refuses instead of guessing: goods outside Annex I (textiles among them), electricity, years before 2026, a missing
quantity or source, products whose units need a rule this module does not have, and processes that do not add up to the
installation. The result is supporting data for an importer. It is not a CBAM declaration and nobody has verified it.
"""
import json
from functools import lru_cache
from pathlib import Path

METHOD = "eu-2025-2547/1"
RECONCILE_PCT = 5.0  # our own limit, not the Regulation's: beyond it the processes do not describe the installation
EXEMPT = ("IS", "LI", "NO", "CH")  # Annex III, point 1
EU = ("AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT",
      "RO", "SK", "SI", "ES", "SE")
STEEL = ("7301", "7302", "730300", "7304", "7305", "7306", "7307", "7308", "730900", "7310", "731100", "7318", "7326")
NOT_STEEL = ("72022", "72023000", "72025000", "72027000", "72028000", "72029100", "72029200", "72029300", "72029910", "72029930",
             "72029980", "7204")
SECTORS = {  # Annex I
    "cement": ("25070080", "25231000", "25232100", "25232900", "25233000", "25239000"),
    "electricity": ("27160000",),
    "fertilisers": ("28080000", "2814", "28342100", "3102", "3105"),
    "iron_steel": ("26011200", "72") + STEEL,
    "aluminium": ("7601", "7603", "7604", "7605", "7606", "7607", "7608", "76090000", "7610", "76110000", "7612", "76130000", "7614", "7616"),
    "hydrogen": ("28041000",)}
EXCEPT = NOT_STEEL + ("31056000",)
CLINKER = ("25231000", "25232100", "25232900", "25239000")  # functional unit: tonnes of clinker contained
NITROGEN = ("28080000", "2814", "3102", "3105")  # functional unit: kg of nitrogen contained


@lru_cache(maxsize=1)
def defaults() -> dict:
    return json.loads((Path(__file__).resolve().parent / "cbam_defaults.json").read_text(encoding="utf-8"))


def digits(cn) -> str:
    return "".join(str(cn or "").split())


def scope(cn) -> dict:
    """Is this CN code covered? {code, valid, covered, sector, indirect}"""
    code = digits(cn)
    if not (code.isascii() and code.isdigit()) or len(code) not in (8, 10) or not 1 <= int(code[:2]) <= 97:
        return {"code": code, "valid": False, "covered": False, "sector": None, "indirect": False}
    sector = None if code.startswith(EXCEPT) else next((s for s, codes in SECTORS.items() if code.startswith(codes)), None)
    # Annex II: iron and steel, aluminium and hydrogen count direct emissions only. Iron ore (2601 12 00) is not in Annex II.
    direct_only = sector in ("aluminium", "hydrogen") or sector == "iron_steel" and not code.startswith("2601")
    return {"code": code, "valid": True, "covered": sector is not None, "sector": sector, "indirect": sector is not None and not direct_only}


def default_value(cn, country, year) -> dict | None:
    """The default in tCO2e per tonne: its table, the value before mark-up and the mark-up of the year."""
    d, s = defaults(), scope(cn)
    if not s["covered"] or year < 2026:
        return None

    def find(table):
        for n in (10, 8, 6, 4):
            if len(s["code"]) >= n and s["code"][:n] in table:
                return s["code"][:n]
        return None
    if country == "UNKNOWN":
        tables = [("unknown_country", d["unknown_country"])]
    else:
        tables = ([("bangladesh", d["bangladesh"])] if country == "BD" else []) + ([("other_countries", d["other_countries"])] if country in ("BD", "OTHER") else [])
    for name, table in tables:
        key = find(table)
        if key:
            value = table[key][-1] if isinstance(table[key], list) else table[key]
            pct = d["mark_up_pct"]["fertilisers" if s["sector"] == "fertilisers" else "other"][str(min(year, 2028))]
            return {"code": key, "table": name, "value": value, "mark_up_pct": pct, "with_mark_up": value * (1 + pct / 100)}
    return None


def _content(code, good):
    """(functional units in one tonne, problem). Annex III equations 64 to 66: a tonne carries the emissions of its clinker or nitrogen."""
    if code.startswith("28342100"):
        return None, "UNIT_NOT_SUPPORTED"
    if code.startswith(CLINKER):
        v = good.get("clinker_share")
        return (v, None) if v is not None and 0 < v <= 1 else (None, "CLINKER_SHARE_MISSING")
    if code.startswith(NITROGEN):
        v = good.get("nitrogen_kg_per_t")
        return (v, None) if v is not None and 0 < v <= 1000 else (None, "NITROGEN_MISSING")
    return 1.0, None


def calculate(data: dict) -> dict:
    """data: see cbam_router models. Returns every good with its specific embedded emissions, or why there is none."""
    problems, notes, goods = [], [], []
    bad = lambda code, **where: problems.append({"code": code, **where})
    year, inst, processes = data.get("year"), data.get("installation") or {}, data.get("processes") or []
    if not year or year < 2026:
        bad("YEAR_NOT_SUPPORTED", year=year)
    start, end = data.get("period_start"), data.get("period_end")
    if not start or not end:
        bad("PERIOD_MISSING")
    elif (str(start), str(end)) != (f"{year}-01-01", f"{year}-12-31"):
        (notes.append({"code": "OTHER_PERIOD", "reason": data["period_reason"]}) if data.get("period_reason") and year and year > 2026
         else bad("PERIOD_NOT_THE_YEAR", year=year))
    if not processes:
        bad("NO_PROCESS")
    if inst.get("direct_t") is None:
        bad("INSTALLATION_TOTAL_MISSING")
    elif not inst.get("source"):
        bad("SOURCE_MISSING", field="installation_direct")

    seen = set()
    for p in processes:
        at = {"process": p.get("name") or p.get("id")}
        before = len(problems)
        rows, units = [], 0.0
        if not p.get("goods"):
            bad("NO_GOODS", **at)
        for g in p.get("goods") or []:
            s, here = scope(g.get("cn")), {**at, "good": g.get("name") or digits(g.get("cn"))}
            if not s["valid"]:
                bad("CN_INVALID", **here)
                continue
            if not s["covered"]:
                bad("CN_NOT_COVERED", **here, cn=s["code"])
                continue
            if s["sector"] == "electricity":
                bad("ELECTRICITY_NOT_SUPPORTED", **here)
                continue
            if s["code"] in seen:
                bad("CN_TWICE", **here, cn=s["code"])  # one production process for each functional unit (Article 4)
            seen.add(s["code"])
            tonnes = g.get("tonnes")
            if not tonnes or tonnes <= 0:
                bad("QUANTITY_MISSING", **here)
            elif not g.get("source"):
                bad("SOURCE_MISSING", field="production", **here)
            content, problem = _content(s["code"], g)
            if problem:
                bad(problem, **here)
            elif s["code"].startswith("7601") and g.get("route") not in ("primary", "secondary"):
                bad("ROUTE_MISSING", **here)
            elif s["code"].startswith("7601") and g["route"] == "primary" and not p.get("pfc_included"):
                bad("PFC_NOT_STATED", **here)
            elif (s["code"].startswith("2808") or s["code"].startswith(("3102", "3105")) and not s["code"].startswith("310210")) and not p.get("n2o_included"):
                bad("N2O_NOT_STATED", **here)
            if tonnes and content:
                units += tonnes * content
                rows.append((g, s, tonnes, content))
        kinds = {(s["sector"], s["indirect"], s["code"].startswith(NITROGEN), s["code"].startswith(CLINKER)) for _, s, *_ in rows}
        if len(kinds) > 1:
            bad("MIXED_GOODS", **at)  # different kinds of functional units need different attribution rules
        if any(s["code"].startswith("2814") for _, s, *_ in rows) and p.get("co_products"):
            bad("CO_PRODUCT_NOT_SUPPORTED", **at)  # attribution by molar ratio (Annex III, A.2) is not built
        direct = p.get("direct_t")
        if direct is None:
            bad("DIRECT_MISSING", **at)
        elif not p.get("source"):
            bad("SOURCE_MISSING", field="direct", **at)
        counts_indirect = bool(rows and rows[0][1]["indirect"])
        mwh, rate, indirect = p.get("electricity_mwh"), p.get("electricity_t_per_mwh"), None
        if mwh is None:
            bad("ELECTRICITY_MISSING", **at)
        elif mwh > 0 and (rate is None or not p.get("electricity_source")):
            (bad if counts_indirect else lambda code, **w: notes.append({"code": code, **w}))("ELECTRICITY_FACTOR_MISSING", **at)
        else:
            indirect = mwh * (rate or 0)
            if mwh > 0 and p.get("electricity_kind") in ("direct_link", "purchase_agreement") and not p.get("electricity_evidence"):
                bad("ELECTRICITY_EVIDENCE_MISSING", **at)
        # Precursors: what each tonne already carries
        carried, own, by_default = {"direct": 0.0, "indirect": 0.0}, [], 0.0
        for q in p.get("precursors") or []:
            s, here = scope(q.get("cn")), {**at, "precursor": q.get("name") or digits(q.get("cn"))}
            if not s["valid"] or not s["covered"]:
                bad("PRECURSOR_NOT_COVERED" if s["valid"] else "CN_INVALID", **here)
                continue
            tonnes, country = q.get("tonnes"), q.get("country") or "UNKNOWN"
            if not tonnes or tonnes <= 0:
                bad("QUANTITY_MISSING", **here)
                continue
            if country in EU or country in EXEMPT:
                own.append({**here, "tonnes": tonnes, "basis": "origin_exempt", "embedded_t": 0.0})
                continue
            if q.get("basis") == "actual":
                d, i = q.get("direct_t_per_t"), q.get("indirect_t_per_t")
                if d is None or (s["indirect"] and i is None) or not q.get("source"):
                    bad("PRECURSOR_VALUE_MISSING", **here)
                    continue
                i = i if s["indirect"] else 0.0  # Annex I, 3.1: the precursor's own list decides whether its electricity counts
                carried["direct"] += tonnes * d
                carried["indirect"] += tonnes * i
                own.append({**here, "tonnes": tonnes, "basis": "actual", "embedded_t": tonnes * (d + i)})
            else:
                v = default_value(q.get("cn"), country if country in ("BD", "UNKNOWN") else "OTHER", year or 0)
                if country not in ("BD", "UNKNOWN", "OTHER"):
                    bad("COUNTRY_TABLE_NOT_INCLUDED", **here, country=country)
                    continue
                if v is None:
                    bad("NO_DEFAULT_VALUE", **here)
                    continue
                carried["direct"] += tonnes * v["with_mark_up"]
                by_default += tonnes * v["with_mark_up"]
                own.append({**here, "tonnes": tonnes, "basis": "default", "embedded_t": tonnes * v["with_mark_up"], "default": v})
        if len(problems) > before or not units:
            continue
        # Equation 55. A negative result is set to zero.
        attributed = max(0.0, direct + (p.get("heat_in_t") or 0) - (p.get("heat_out_t") or 0) + (p.get("waste_gas_in_t") or 0)
                         - (p.get("waste_gas_out_t") or 0) - (p.get("electricity_out_t") or 0))
        for g, s, tonnes, content in rows:  # equations 57 to 66
            share = content / units
            d = (attributed + carried["direct"]) * share
            i = ((indirect or 0.0) if s["indirect"] else 0.0) * share + carried["indirect"] * share
            v = default_value(s["code"], data.get("country") or "BD", year)
            goods.append({**at, "good": g.get("name") or s["code"], "cn": s["code"], "sector": s["sector"], "tonnes": tonnes,
                          "functional_units": tonnes * content, "own_direct": attributed * share, "direct": d, "indirect": i,
                          "indirect_for_information": None if s["indirect"] or indirect is None else indirect * share,
                          "specific": d + i, "embedded_t": (d + i) * tonnes,
                          "default_share_pct": 100 * by_default * share / (d + i) if d + i else 0.0, "default_value": v})
        if own:
            notes.append({"code": "PRECURSORS", **at, "rows": own})
    # Equation 41: do the processes add up to the installation?
    total, parts = inst.get("direct_t"), [p.get("direct_t") for p in processes]
    reconciliation = None
    if total is not None and parts and None not in parts:
        found = sum(parts)
        gap = abs(found - total) / total * 100 if total else (0.0 if not found else 100.0)
        reconciliation = {"installation_t": total, "processes_t": found, "difference_t": found - total, "difference_pct": gap,
                          "factor": total / found if found else None, "limit_pct": RECONCILE_PCT}
        if gap > RECONCILE_PCT:
            bad("DOES_NOT_RECONCILE", difference_pct=gap)
    done = not problems
    return {"method": METHOD, "status": "CALCULATED" if done else "NOT_CALCULABLE", "verification": "NOT_VERIFIED", "year": year,
            "goods": goods if done else [], "problems": problems, "notes": notes, "reconciliation": reconciliation,
            "embedded_t": sum(g["embedded_t"] for g in goods) if done else None,
            "own_direct_t": sum(g["own_direct"] * g["tonnes"] for g in goods) if done else None}
