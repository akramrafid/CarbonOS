"""
Counting the same thing twice: number ranges, monitoring periods, evidence, registry references, claims.

Serial numbers of registries are blocks. Part of a block can be retired, so two entries clash when their ranges overlap, and not only
when their text is equal. Everything here compares records of one organization. It is no search in any registry, and no finding is a
legal decision about double counting. Pure functions.
"""
import re
import unicodedata

BLOCKS, WARNING, NOTE = "BLOCKS", "WARNING", "NOTE"
SCOPE = "THIS_ORGANIZATION_ONLY"
USED = ("RETIRED", "CANCELLED", "TRANSFERRED")  # each takes the units away; only one of them can happen to a unit
MOST = 10 ** 15  # digits that every database and browser here keeps exactly
MEASURED = ("BILL", "METER", "GEO", "FIELD")    # evidence that stands for an amount
_DASHES = re.compile("[\u2010-\u2015\u2212\uFE58\uFE63\uFF0D]")


def finding(code, level, *subjects, **detail) -> dict:
    return {"code": code, "level": level, "subjects": [str(s) for s in subjects], "detail": detail, "scope": SCOPE}


def tidy(text) -> str:
    """One spelling for what looks the same: width, case, spaces and dashes."""
    return _DASHES.sub("-", re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(text or "")))).upper()


def series(programme, prefix, suffix) -> str:
    """Blocks are compared within one series. The programme belongs to it: two registries may use the same numbers."""
    return "|".join(tidy(x) for x in (programme, prefix, suffix))


def block(first, last, quantity) -> tuple:
    """The range as numbers. The quantity on the registry's document must be the length of the range."""
    if not (0 <= first <= last < MOST):
        raise ValueError("RANGE_NOT_READABLE")
    if last - first + 1 != quantity:
        raise ValueError("QUANTITY_DOES_NOT_FIT_RANGE")
    return first, last


def overlap(a, b) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


def free(whole, taken) -> list:
    """What is left of a block after the ranges in `taken`, in order."""
    out, at = [], whole[0]
    for first, last in sorted(taken):
        if first > at:
            out.append((at, min(first - 1, whole[1])))
        at = max(at, last + 1)
    if at <= whole[1]:
        out.append((at, whole[1]))
    return out


def size(ranges) -> int:
    return sum(last - first + 1 for first, last in ranges)


def periods(rows, start, may_be_lost) -> list:
    """`rows`: [(id, first day, last day)]. Two periods never share a day, and nothing before the start of the project counts.
    A day between two periods is a gap: it blocks where stored carbon can be lost (VCS Standard v4.7, 3.5.6 and 3.5.7), and is a warning elsewhere."""
    out, rows = [], sorted(rows, key=lambda r: (r[1], r[2], str(r[0])))
    for i, (key, first, last) in enumerate(rows):
        if last < first:
            out.append(finding("PERIOD_ENDS_BEFORE_IT_STARTS", BLOCKS, key))
        if start and first < start:
            out.append(finding("PERIOD_BEFORE_PROJECT_START", BLOCKS, key, start=start.isoformat()))
        for other, o_first, o_last in rows[i + 1:]:
            if overlap((first, last), (o_first, o_last)):
                out.append(finding("PERIODS_OVERLAP", BLOCKS, key, other, first=max(first, o_first).isoformat(), last=min(last, o_last).isoformat()))
    reached = None
    for key, first, last in rows:
        if reached and (first - reached[1]).days > 1:
            out.append(finding("PERIODS_LEAVE_A_GAP", BLOCKS if may_be_lost else WARNING, reached[0], key, days=(first - reached[1]).days - 1))
        if reached is None or last > reached[1]:
            reached = (key, last)
    return out


def references(rows) -> list:
    """`rows`: [(project, programme, reference)]. One project of a registry belongs to one project here."""
    seen, out = {}, []
    for project, programme, reference in rows:
        key = (tidy(programme), tidy(reference))
        if seen.setdefault(key, project) != project:
            out.append(finding("REGISTRY_REFERENCE_USED_TWICE", BLOCKS, seen[key], project, reference=str(reference)))
    return out


def evidence(rows) -> list:
    """`rows`: [{"id", "project", "source", "source_id", "sha256", "first", "last", "facility"}]. The same measurement for two projects, and a meter beside
    the bill for the same electricity: both are fine for comparing, never for adding."""
    groups = {}
    for n, r in enumerate(rows):
        groups.setdefault(("source", r["source"], r["source_id"]), []).append(n)
        if r["sha256"]:
            groups.setdefault(("sha", r["sha256"]), []).append(n)
        if r["facility"] and r["source"] in ("BILL", "METER"):
            groups.setdefault(("facility", r["facility"]), []).append(n)
    pairs = {}
    for (why, *_), members in groups.items():
        for i, n in enumerate(members):
            for m in members[i + 1:]:
                if why != "facility" or rows[n]["source"] != rows[m]["source"]:
                    pairs[n, m] = pairs.get((n, m), False) or why != "facility"
    out = []
    for (n, m), same in sorted(pairs.items()):
        a, b = rows[n], rows[m]
        together = None in (a["first"], a["last"], b["first"], b["last"]) or overlap((a["first"], a["last"]), (b["first"], b["last"]))
        if same and a["project"] != b["project"]:
            measured = a["source"] in MEASURED and together
            out.append(finding("EVIDENCE_USED_BY_TWO_PROJECTS", BLOCKS if measured else NOTE, a["id"], b["id"], projects=[a["project"], b["project"]]))
        elif together:
            out.append(finding("EVIDENCE_LISTED_TWICE" if same else "METER_AND_BILL_FOR_THE_SAME_TIME", WARNING, a["id"], b["id"]))
    return out


def same_place(rows) -> list:
    """`rows`: [(project, facility, category)]. Two projects of one kind at one facility may count one saving twice."""
    seen, out = {}, []
    for project, facility, category in rows:
        if facility and seen.setdefault((facility, category), project) != project:
            out.append(finding("SAME_KIND_AT_SAME_FACILITY", WARNING, seen[facility, category], project))
    return out


def claims(units, inventory, certificates) -> list:
    """
    What the organization tells others against what it counts for itself.
    `units`: [(lot, facility, first day, last day, units given to others or retired)]; `inventory`: [(period, facilities, first, last)] of the own ledger;
    `certificates`: [(id, facility, first, last)] of energy certificates.
    """
    out = []
    for lot, facility, first, last, used in units:
        for key, places, p_first, p_last in inventory:
            if used and facility in places and overlap((first, last), (p_first, p_last)):
                out.append(finding("REDUCTION_ALSO_IN_OWN_INVENTORY", WARNING, lot, key))
        for key, place, c_first, c_last in certificates:
            if facility and place == facility and overlap((first, last), (c_first, c_last)):
                out.append(finding("ENERGY_ALSO_CLAIMED_BY_CERTIFICATE", BLOCKS, lot, key))
    return out


def vintage(lot, first, last, windows) -> list:
    """Units belong to a time that was monitored. `windows`: [(first, last)] of the periods of the project."""
    if any(w[0] <= first and last <= w[1] for w in windows):
        return []
    return [finding("VINTAGE_OUTSIDE_MONITORED_PERIODS", WARNING, lot)]
