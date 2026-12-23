"""
Base-year policy, changes and restatements (GHG Protocol Corporate Standard, ch. 5; the arithmetic is in base_year.py).

* A policy version is proposed by one administrator and approved by another. A version is never edited.
* A structural change takes its shares from the facility's dated ownership entries, not from the person who enters it.
* A second person approves each change. Approved changes are tested together against the threshold.
* A restatement applies them: it creates the next policy version. Earlier versions and locked reports stay as they are.
"""
import datetime as dt
import json
from decimal import Decimal

from . import accounting, base_year
from .ledger import (DomainError, _accounting_facilities, _assert_independent_reviewer, _fresh, _get, _jsonable, _need, _now,
                     _ownership_rows, _ownership_spans, _serialize, audit)
from .ledger_models import (BaseYearChange, BaseYearPolicy, BaseYearRestatement, Facility, FacilityOwnership,
                            ReportingPeriod, ReportSnapshot)

ZERO = Decimal(0)
FIELDS = {"scope1": "base_year_scope1_tco2e", "scope2": "base_year_scope2_tco2e", "scope3": "base_year_scope3_tco2e"}
# These follow from who owns or controls a facility, so they must point at the ownership entry.
OWNERSHIP_KINDS = ("acquisition", "divestment", "operational_control_change", "financial_control_change", "equity_share_change")


def _rows(db, principal, model, *filters):
    return db.query(model).filter(model.organization_id == principal.organization_id, *filters)


def current(db, principal):
    return _rows(db, principal, BaseYearPolicy, BaseYearPolicy.status == "APPROVED").populate_existing().first()


def _needs_policy(db, principal):
    policy = current(db, principal)
    if policy is None:
        raise DomainError(404, "No approved base-year policy for this organization")
    return policy


def _figures(policy):
    return {s: None if getattr(policy, c) is None else Decimal(getattr(policy, c)) for s, c in FIELDS.items()}


def _changes(db, principal, *status):
    return _rows(db, principal, BaseYearChange, BaseYearChange.status.in_(status)).order_by(
        BaseYearChange.effective_date, BaseYearChange.id).populate_existing().all()


def _counted(row):
    return base_year.Change(row.id, row.kind, {"scope1": row.scope1_tco2e, "scope2": row.scope2_tco2e, "scope3": row.scope3_tco2e},
                            Decimal(row.share_before), Decimal(row.share_after))


def _assess(policy, changes):
    return base_year.assess(_figures(policy), [_counted(c) for c in changes], Decimal(policy.significance_threshold_pct),
                            policy.cumulative_basis)


def _share_on(facility, spans, boundary_method, day):
    probe = accounting.Activity("share", facility.id, "electricity", ZERO, "kWh", day, day)
    share, err, detail = accounting.activity_inclusion_share(probe, facility, boundary_method, spans)
    if err:
        raise DomainError(409, detail)
    return share


def _transitions(db, principal, period):
    """[(entry, share before, share after, date)] for each change of the organization's share after the base year began."""
    spans = _ownership_spans(db, principal)
    facs = _accounting_facilities(_rows(db, principal, Facility).all())
    out = []
    for row in _ownership_rows(db, principal):
        if row.effective_from <= period.start_date:
            continue
        before = _share_on(facs[row.facility_id], spans, period.boundary_method, row.effective_from - dt.timedelta(days=1))
        after = _share_on(facs[row.facility_id], spans, period.boundary_method, row.effective_from)
        if before != after:
            out.append((row, before, after, row.effective_from))
    # An entry that ends with nothing after it is a sale: the share falls to zero on the next day.
    for row in _ownership_rows(db, principal):
        if row.effective_to and row.effective_to >= period.start_date:
            day = row.effective_to + dt.timedelta(days=1)
            before = _share_on(facs[row.facility_id], spans, period.boundary_method, row.effective_to)
            if before and not _share_on(facs[row.facility_id], spans, period.boundary_method, day) \
                    and not any(r.facility_id == row.facility_id and r.effective_from == day for r, *_ in out):
                out.append((row, before, ZERO, day))
    return out


def state(db, principal):
    """What a calculation depends on: it goes into the input hash, so a run with an older base year cannot be locked."""
    policy = current(db, principal)
    if policy is None:
        return None
    return [policy.id, policy.version, [[c.id, c.status] for c in _changes(db, principal, "APPROVED", "PENDING", "APPLIED")]]


def assessment(db, principal):
    """The base-year block of a report: the policy, the changes and whether a recalculation is due."""
    policy = current(db, principal)
    if policy is None:
        return {"status": "NOT_SET", "detail": "No base year has been approved, so emissions over time are not compared"}
    period = _get(db, ReportingPeriod, principal, policy.base_year_period_id)
    approved = _changes(db, principal, "APPROVED")
    seen = {(c.ownership_id, c.effective_date) for c in _changes(db, principal, "PENDING", "APPROVED", "APPLIED")}
    open_ = [{"facility_id": r.facility_id, "ownership_id": r.id, "share_before": b, "share_after": a,
              "effective_date": d} for r, b, a, d in _transitions(db, principal, period)]
    open_ = [t for t in open_ if (t["ownership_id"], t["effective_date"]) not in seen]
    result = _assess(policy, approved)
    result["policy"] = {"id": policy.id, "version": policy.version, "period_id": period.id, "period": period.name,
                        "start_date": period.start_date, "end_date": period.end_date, "source": policy.source,
                        "evidence": policy.evidence, "snapshot_id": policy.snapshot_id, "reviewed_by": policy.reviewed_by,
                        "figures_tco2e": _figures(policy)}
    result["pending_changes"] = len(_changes(db, principal, "PENDING"))
    result["ownership_changes_not_assessed"] = open_
    if open_ and result["status"] in ("NO_CHANGES", "BELOW_THRESHOLD"):
        result["status"] = "UNKNOWN"  # a change nobody has measured is not a small change
    return _jsonable(result)


# --- policy ----------------------------------------------------------------------------------------

def _no_open_changes(db, principal, period_id, figures):
    """New figures or another base year could contain a recorded change already; counting it again would be wrong."""
    now = current(db, principal)
    if now and (now.base_year_period_id, _figures(now)) != (period_id, figures) and _changes(db, principal, "PENDING", "APPROVED"):
        db.rollback()
        raise DomainError(409, "Recorded base-year changes are open: reject them, or apply them with a restatement, before the "
                               "base year or its figures change")


def propose_policy(db, principal, data):
    _need(principal, "admin")
    data = dict(data)
    period = _get(db, ReportingPeriod, principal, data["base_year_period_id"])
    _serialize(db, principal)
    if _rows(db, principal, BaseYearPolicy, BaseYearPolicy.status == "PENDING").first():
        raise DomainError(409, "A base-year proposal is already waiting for review")
    figures = {s: data.pop(c, None) for s, c in FIELDS.items()}
    if all(v is None for v in figures.values()):
        snap = _rows(db, principal, ReportSnapshot, ReportSnapshot.period_id == period.id) \
            .order_by(ReportSnapshot.revision.desc()).first()
        if snap is None:
            raise DomainError(422, "Lock the base year's report first, or give its emissions and the evidence for them")
        t = json.loads(snap.content)["totals_tco2e"]
        figures = {"scope1": t["scope1"], "scope2": t["scope2_location_based"], "scope3": t.get("scope3")}
        data.update(source="SNAPSHOT", snapshot_id=snap.id,
                    evidence=f"Locked report of {period.name}, revision {snap.revision}, SHA-256 {snap.content_sha256}")
    else:
        if figures["scope1"] is None or figures["scope2"] is None:
            raise DomainError(422, "Give both Scope 1 and Scope 2 of the base year")
        if not (data.get("evidence") or "").strip():
            raise DomainError(422, "State the evidence for base-year emissions that do not come from a locked report")
        data["source"] = "ENTERED"
    figures = {s: None if v is None else Decimal(str(v)) for s, v in figures.items()}
    _no_open_changes(db, principal, period.id, figures)
    last = _rows(db, principal, BaseYearPolicy).order_by(BaseYearPolicy.version.desc()).first()
    policy = BaseYearPolicy(organization_id=principal.organization_id, version=last.version + 1 if last else 1, status="PENDING",
                            updated_by=principal.sub, **data, **{c: figures[s] for s, c in FIELDS.items()})
    db.add(policy)
    db.flush()
    audit(db, principal, "base_year_policy.propose", "base_year_policy", policy.id, {**data, "figures_tco2e": figures})
    db.commit()
    return policy


def _replace_current(db, principal, policy):
    old = current(db, principal)
    if old:
        old.status = "SUPERSEDED"
        db.flush()  # one approved version at a time, also inside this transaction
    policy.status = "APPROVED"


def _decide(db, principal, model, id, author, approve, comment, noun):
    row = _get(db, model, principal, id)
    _serialize(db, principal)
    row = _fresh(db, row)
    if row.status != "PENDING":
        raise DomainError(409, f"This {noun} is already {row.status}")
    _assert_independent_reviewer(db, principal, getattr(row, author), noun=noun)
    if not approve and not (comment or "").strip():
        raise DomainError(422, f"Say why the {noun} is rejected")
    row.reviewed_by, row.reviewed_at, row.review_comment = principal.sub, _now(), comment
    return row


def review_policy(db, principal, policy_id, approve, comment=None):
    _need(principal, "admin")
    policy = _decide(db, principal, BaseYearPolicy, policy_id, "updated_by", approve, comment, "base-year policy")
    if approve:
        if _rows(db, principal, BaseYearRestatement, BaseYearRestatement.status == "PENDING").first():
            db.rollback()
            raise DomainError(409, "Decide the waiting restatement first; it rests on the current policy")
        _no_open_changes(db, principal, policy.base_year_period_id, _figures(policy))
        _replace_current(db, principal, policy)
    else:
        policy.status = "REJECTED"
    audit(db, principal, f"base_year_policy.{'approve' if approve else 'reject'}", "base_year_policy", policy.id,
          {"version": policy.version, "comment": comment})
    db.commit()
    return policy


# --- changes ---------------------------------------------------------------------------------------

def record_change(db, principal, data):
    """One acquisition, sale, change of control or share, change of method, or correction."""
    _need(principal, "admin")
    data = dict(data)
    policy = _needs_policy(db, principal)
    period = _get(db, ReportingPeriod, principal, policy.base_year_period_id)
    _serialize(db, principal)
    kind, ownership_id = data["kind"], data.get("ownership_id")
    if kind not in base_year.KINDS:
        raise DomainError(422, f"Unknown change '{kind}'")
    if (kind in OWNERSHIP_KINDS) != bool(ownership_id):
        raise DomainError(422, "This change needs the facility's dated ownership entry" if kind in OWNERSHIP_KINDS else
                               f"A {kind} does not follow from an ownership entry")
    if ownership_id:
        row = _get(db, FacilityOwnership, principal, ownership_id)
        if row.voided_at is not None:
            raise DomainError(409, "That ownership entry is void")
        shares = [t for t in _transitions(db, principal, period) if t[0].id == row.id]
        if kind == "divestment":  # an entry can both begin and end after the base year; a sale is its end
            shares = [t for t in shares if t[2] < t[1]]
        if not shares:
            raise DomainError(422, f"This entry does not change the {period.boundary_method} share after the base year began")
        _, before, after, day = shares[-1] if kind == "divestment" else shares[0]
        if (kind == "acquisition" and after < before) or (kind == "divestment" and after > before):
            raise DomainError(422, f"The share goes from {before:%} to {after:%}: that is not a {kind}")
        if any(data.get(f"{s}_tco2e") is not None and data[f"{s}_tco2e"] < 0 for s in base_year.SCOPES):
            raise DomainError(422, "Give the base-year emissions of the whole facility; its share is applied here")
        data.update(facility_id=row.facility_id, effective_date=day, share_before=before, share_after=after)
    else:
        if data.get("facility_id"):
            _get(db, Facility, principal, data["facility_id"])
        if not data.get("effective_date"):
            raise DomainError(422, "Give the date from which the change applies")
        data.update(share_before=ZERO, share_after=Decimal(1))  # the figures are signed differences
    if ownership_id and _rows(db, principal, BaseYearChange, BaseYearChange.ownership_id == ownership_id,
                              BaseYearChange.effective_date == data["effective_date"], BaseYearChange.status != "REJECTED").first():
        raise DomainError(409, "This ownership entry has already been measured against the base year")
    change = BaseYearChange(organization_id=principal.organization_id, created_by=principal.sub, status="PENDING", **data)
    db.add(change)
    db.flush()
    audit(db, principal, "base_year_change.create", "base_year_change", change.id, data)
    db.commit()
    return change


def review_change(db, principal, change_id, approve, comment=None):
    _need(principal, "review")
    change = _decide(db, principal, BaseYearChange, change_id, "created_by", approve, comment, "base-year change")
    change.status = "APPROVED" if approve else "REJECTED"
    audit(db, principal, f"base_year_change.{'approve' if approve else 'reject'}", "base_year_change", change.id, {"comment": comment})
    db.commit()
    return change


def what_if(db, principal, delta_tco2e, reason):
    """Would one more change of this size require a recalculation? Nothing is stored."""
    _need(principal, "read")
    policy = _needs_policy(db, principal)
    extra = base_year.Change("what-if", "data_correction", {"scope1": Decimal(str(delta_tco2e)), "scope2": ZERO, "scope3": ZERO})
    result = base_year.assess(_figures(policy), [_counted(c) for c in _changes(db, principal, "APPROVED")] + [extra],
                              Decimal(policy.significance_threshold_pct), policy.cumulative_basis)
    del result["recalculated"]  # the question names no scope
    return _jsonable({**result, "reason": reason, "policy_version": policy.version, "stored": False})


# --- restatement ------------------------------------------------------------------------------------

def request_restatement(db, principal, reason):
    _need(principal, "admin")
    _serialize(db, principal)
    policy = _needs_policy(db, principal)
    if _rows(db, principal, BaseYearRestatement, BaseYearRestatement.status == "PENDING").first():
        raise DomainError(409, "A base-year restatement is already waiting for review")
    changes = _changes(db, principal, "APPROVED")
    if not changes:
        raise DomainError(409, "There is no approved change to apply")
    result = _assess(policy, changes)
    if result["unknown"]:
        raise DomainError(409, "The base-year emissions of a change are not known, so the base year cannot be recalculated")
    row = BaseYearRestatement(organization_id=principal.organization_id, from_version=policy.version, status="PENDING",
                              assessment=_jsonable(result), reason=reason, requested_by=principal.sub)
    db.add(row)
    db.flush()
    audit(db, principal, "base_year_restatement.request", "base_year_restatement", row.id,
          {"from_version": policy.version, "reason": reason, "changes": [c.id for c in changes]})
    db.commit()
    return row


def review_restatement(db, principal, restatement_id, approve, comment=None):
    _need(principal, "admin")
    row = _decide(db, principal, BaseYearRestatement, restatement_id, "requested_by", approve, comment, "base-year restatement")
    if not approve:
        row.status = "REJECTED"
    else:
        policy, changes = _needs_policy(db, principal), _changes(db, principal, "APPROVED")
        result = _assess(policy, changes)
        if policy.version != row.from_version or _jsonable(result) != row.assessment:
            db.rollback()
            raise DomainError(409, "The policy or the approved changes are different from those in the request; reject it and "
                                   "request the restatement again")
        last = _rows(db, principal, BaseYearPolicy).order_by(BaseYearPolicy.version.desc()).first()
        new = BaseYearPolicy(
            organization_id=principal.organization_id, version=last.version + 1, status="PENDING", source="RESTATEMENT",
            base_year_period_id=policy.base_year_period_id, significance_threshold_pct=policy.significance_threshold_pct,
            cumulative_basis=policy.cumulative_basis, snapshot_id=policy.snapshot_id, reason=row.reason,
            evidence=f"Version {policy.version} recalculated for {len(changes)} approved change(s), restatement {row.id}",
            updated_by=row.requested_by, reviewed_by=principal.sub, reviewed_at=_now(), review_comment=comment,
            **{c: result["recalculated"].get(s) for s, c in FIELDS.items()})
        _replace_current(db, principal, new)
        db.add(new)
        row.status, row.to_version = "APPROVED", new.version
        for c in changes:
            c.status, c.restatement_id = "APPLIED", row.id
    db.flush()
    audit(db, principal, f"base_year_restatement.{'approve' if approve else 'reject'}", "base_year_restatement", row.id,
          {"to_version": row.to_version, "comment": comment})
    db.commit()
    return row
