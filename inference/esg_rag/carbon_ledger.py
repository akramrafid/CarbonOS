"""
Units that a registry issued, written down from its document, and what the registry did with them afterwards.

CarbonOS issues nothing, sells nothing and moves nothing. A block is typed in by one person and confirmed by another; the same holds for
every retirement, cancellation, transfer and reversal. Numbers are never generated. In an example workspace every number starts with SIM-.
The database refuses an overlap even when two requests arrive at the same moment (carbon_tables.RULES).
"""
from collections import defaultdict

from sqlalchemy.exc import DBAPIError, IntegrityError

from . import carbon_integrity as ci
from .carbon_service import EXAMPLE, _all, _event_out, by_subject, project_of, said, say, stage_of, standing, whole
from .carbon_tables import CarbonEntry, CarbonEvent, CarbonLot
from . import climate_series as cs
from .evidence_service import CodedError
from .ledger import _assert_independent_reviewer, _get, _need, _serialize, audit
from .ledger_models import EvidenceDocument, _now

NATURE = {EXAMPLE: "SIMULATED", "APPROVED_RECORDS": "RECORDED_FROM_REGISTRY_DOCUMENT"}
_REFUSALS = {"these serial numbers are recorded already": ("SERIALS_RECORDED_ALREADY", "Some of these serial numbers are recorded already"),
             "these units were used already": ("UNITS_USED_ALREADY", "Some of these units were retired, cancelled or transferred already"),
             "the units are not in a confirmed block": ("UNITS_NOT_CONFIRMED", "These units are not part of a confirmed block"),
             "a block with used units is not taken back": ("BLOCK_HAS_ENTRIES", "Take back the entries of this block first"),
             "nobody decides about an own entry": ("OWN_ENTRY", "Somebody else must decide about this entry"),
             "taking back needs two people": ("SECOND_PERSON_NEEDED", "Another person must confirm this")}


def _store(db, *rows):
    """Write, and turn a refusal of the database into a plain answer. The unique key of a repeated request is answered by the caller."""
    try:
        for r in rows:
            db.add(r)
        db.flush()
    except DBAPIError as e:
        db.rollback()
        for words, (code, text) in _REFUSALS.items():
            if words in str(e.orig):
                raise CodedError(409, code, text) from None
        raise


def _proof(db, principal, evidence_id, origin):
    if origin == EXAMPLE:
        if evidence_id:
            raise CodedError(422, "SIMULATED_HAS_NO_PROOF", "A simulated unit has no registry document")
        return None
    if not evidence_id:
        raise CodedError(422, "PROOF_NEEDED", "Choose the document of the registry")
    doc = _get(db, EvidenceDocument, principal, evidence_id)
    if doc.status != "APPROVED":
        raise CodedError(409, "PROOF_NOT_ACCEPTED", "The document was not accepted by a second person yet")
    return doc.id


def _again(db, principal, model, key, values):
    """The row of an earlier request with the same key. The same key with other content is refused."""
    row = _all(db, principal, model, client_key=key).first()
    if row and any(getattr(row, k) != v for k, v in values.items()):
        raise CodedError(409, "KEY_USED_FOR_SOMETHING_ELSE", "This key was used for another entry")
    return row


def propose_lot(db, principal, project_id, data) -> CarbonLot:
    _need(principal, "write")
    whole(principal)  # numbers of every project are compared
    p = project_of(db, principal, project_id)
    _serialize(db, principal)
    origin = cs.data_origin(db, principal)
    prefix = ci.tidy(data["prefix"])
    if origin == EXAMPLE and not prefix.startswith("SIM-"):
        raise CodedError(422, "SIMULATED_NEEDS_MARK", "In an example, every serial number starts with SIM-")
    if origin != EXAMPLE and prefix.startswith("SIM"):
        raise CodedError(422, "SIMULATED_ONLY_IN_EXAMPLE", "Simulated units exist in an example workspace only")
    try:
        first, last = ci.block(data["first_no"], data["last_no"], data["quantity"])
    except ValueError as e:
        raise CodedError(422, str(e), "The quantity must be the number of serial numbers from the first to the last") from None
    if data["vintage_end"] < data["vintage_start"]:
        raise CodedError(422, "PERIOD_ENDS_BEFORE_IT_STARTS", "The vintage ends before it starts")
    suffix = ci.tidy(data.get("suffix"))
    values = dict(project_id=p.id, programme=data["programme"].strip(), registry_reference=data["registry_reference"].strip(), issuance_reference=data["issuance_reference"].strip(), prefix=prefix, suffix=suffix,
                  first_no=first, last_no=last, vintage_start=data["vintage_start"], vintage_end=data["vintage_end"], holder=data["holder"].strip())
    done = _again(db, principal, CarbonLot, data["client_key"], values)
    if done:
        return done
    if stage_of(_all(db, principal, CarbonEvent, project_id=p.id).order_by(CarbonEvent.seq).all()) == "WITHDRAWN":
        raise CodedError(409, "PROJECT_IS_OVER", "This project was withdrawn")
    lot = CarbonLot(organization_id=principal.organization_id, data_origin=origin, series=ci.series(data["programme"], prefix, suffix), quantity=last - first + 1, unit="tCO2e",
                    evidence_id=_proof(db, principal, data.get("evidence_id"), origin), client_key=data["client_key"], created_by=principal.sub, **values)
    _store(db, lot)
    audit(db, principal, "carbon_lot.propose", "carbon_lot", lot.id, {"project": p.id, "series": lot.series, "first": first, "last": last})
    db.commit()
    return lot


def propose_entry(db, principal, lot_id, data) -> CarbonEntry:
    """What the registry did. The units are held from now on, so that nobody proposes them a second time while a decision is open."""
    _need(principal, "write")
    lot = _get(db, CarbonLot, principal, lot_id)
    _serialize(db, principal)
    values = dict(lot_id=lot.id, kind=data["kind"], first_no=data["first_no"], last_no=data["last_no"], effective_on=data["effective_on"], counterpart=(data.get("counterpart") or "").strip() or None,
                  reason=data["reason"].strip(), registry_reference=data["registry_reference"].strip())
    done = _again(db, principal, CarbonEntry, data["client_key"], values)
    if done:
        return done
    if data["last_no"] < data["first_no"]:
        raise CodedError(422, "RANGE_NOT_READABLE", "The last number is smaller than the first")
    if data["kind"] == "TRANSFERRED" and not values["counterpart"]:
        raise CodedError(422, "NEW_HOLDER_NEEDED", "Name the new holder")
    if data["effective_on"] > _now().date() or data["effective_on"] < lot.vintage_start:
        raise CodedError(422, "DATE_NOT_POSSIBLE", "The day lies in the future or before the vintage of the units")
    entry = CarbonEntry(organization_id=principal.organization_id, project_id=lot.project_id, evidence_id=_proof(db, principal, data.get("evidence_id"), lot.data_origin), client_key=data["client_key"], created_by=principal.sub, **values)
    _store(db, entry)
    audit(db, principal, "carbon_entry.propose", "carbon_entry", entry.id, {"lot": lot.id, "kind": entry.kind, "first": entry.first_no, "last": entry.last_no})
    db.commit()
    return entry


def _subject(db, principal, kind, row_id):
    return _get(db, {"LOT": CarbonLot, "ENTRY": CarbonEntry}[kind], principal, row_id)


def decide(db, principal, kind, row_id, decision, comment) -> None:
    _need(principal, "review")
    row = _subject(db, principal, kind, row_id)
    _assert_independent_reviewer(db, principal, row.created_by, "entry")
    _serialize(db, principal)
    if standing(_all(db, principal, CarbonEvent, subject_id=row.id).all()) != "WAITING":
        raise CodedError(409, "DECIDED_ALREADY", "Somebody decided about this entry already")
    _decided(db, principal, row, kind, decision, comment)


def _decided(db, principal, row, kind, code, comment):
    try:
        say(db, principal, row.project_id, kind, row.id, code, {"comment": comment})
        db.commit()
    except DBAPIError as e:
        db.rollback()
        for words, (name, text) in _REFUSALS.items():
            if words in str(e.orig):
                raise CodedError(409, name, text) from None
        if not isinstance(e, IntegrityError):
            raise
        raise CodedError(409, "DECIDED_ALREADY", "Somebody decided about this entry already") from None


def take_back(db, principal, kind, row_id, reason) -> str:
    """For a mistake in this book, never for undoing what a registry did. One person asks, another one confirms; both rows stay."""
    _need(principal, "review")
    row = _subject(db, principal, kind, row_id)
    _serialize(db, principal)
    events = _all(db, principal, CarbonEvent, subject_id=row.id).all()
    if standing(events) != "ACCEPTED":
        raise CodedError(409, "NOT_CONFIRMED", "Only a confirmed entry can be taken back")
    asked = next((e for e in events if e.code == "VOID_PROPOSED"), None)
    if asked and asked.actor == principal.sub:
        raise CodedError(403, "SECOND_PERSON_NEEDED", "Another person must confirm this")
    if asked:
        _assert_independent_reviewer(db, principal, asked.actor, "entry")
    _decided(db, principal, row, kind, "VOIDED" if asked else "VOID_PROPOSED", reason)
    return "VOIDED" if asked else "VOID_PROPOSED"


# --- reading ---------------------------------------------------------------------------------------------------------------

SHOWN = 100  # entries of one block in one answer, newest first; the sums are over all of them
_LOT = ("id", "project_id", "programme", "registry_reference", "issuance_reference", "prefix", "suffix", "first_no", "last_no", "quantity", "unit", "vintage_start", "vintage_end", "holder", "evidence_id", "created_by", "created_at")
_ENTRY = ("id", "kind", "first_no", "last_no", "effective_on", "counterpart", "reason", "registry_reference", "evidence_id", "created_by", "created_at")


def book(db, principal, project_id=None, lot_id=None) -> list:
    """Blocks with their entries and what is left. The amounts are counted from the ranges of all entries, never stored."""
    _need(principal, "read")
    where = {k: v for k, v in (("project_id", project_id), ("id", lot_id)) if v}
    lots = _all(db, principal, CarbonLot, **where).order_by(CarbonLot.created_at, CarbonLot.id).all()
    inside = {"project_id": project_id} if project_id else {"project_id": lots[0].project_id} if lot_id and lots else {}
    entries, codes = defaultdict(list), defaultdict(set)
    rows = _all(db, principal, CarbonEntry, **({"lot_id": lot_id} if lot_id else inside)).with_entities(CarbonEntry.id, CarbonEntry.lot_id, CarbonEntry.kind, CarbonEntry.first_no, CarbonEntry.last_no)
    for e in rows.order_by(CarbonEntry.created_at.desc(), CarbonEntry.id):
        entries[e.lot_id].append(e)
    for subject, code in _all(db, principal, CarbonEvent, **inside).filter(CarbonEvent.subject.in_(("LOT", "ENTRY"))).with_entities(CarbonEvent.subject_id, CarbonEvent.code):
        codes[subject].add(code)
    seen = [e.id for x in lots for e in entries[x.id][:SHOWN]]
    whole_rows = {e.id: e for e in _all(db, principal, CarbonEntry).filter(CarbonEntry.id.in_(seen))} if seen else {}
    about = by_subject(_all(db, principal, CarbonEvent).filter(CarbonEvent.subject_id.in_(seen + [x.id for x in lots])).order_by(CarbonEvent.created_at, CarbonEvent.seq).all())
    out = []
    for x in lots:
        state, sums = said(codes[x.id]), defaultdict(int)
        taken = []
        for e in entries[x.id]:
            how = said(codes[e.id]) if e.id in codes else "WAITING"
            if how == "ACCEPTED":
                sums[e.kind] += e.last_no - e.first_no + 1
            if how in ("ACCEPTED", "WAITING") and e.kind in ci.USED:
                taken.append((e.first_no, e.last_no))
                sums["WAITING"] += (e.last_no - e.first_no + 1) * (how == "WAITING")
        left = ci.free((x.first_no, x.last_no), taken) if state == "ACCEPTED" else []
        out.append({**{k: getattr(x, k) for k in _LOT}, "nature": NATURE[x.data_origin], "state": state, "events": [_event_out(e) for e in about.get(x.id, [])],
                    "left": [{"first_no": a, "last_no": b, "quantity": b - a + 1} for a, b in left[:SHOWN]], "left_quantity": ci.size(left), **{f"{k.lower()}_quantity": sums[k] for k in ("WAITING", "RETIRED", "CANCELLED", "TRANSFERRED", "REVERSED")},
                    "entries_total": len(entries[x.id]), "entries": [{**{k: getattr(whole_rows[e.id], k) for k in _ENTRY}, "quantity": e.last_no - e.first_no + 1, "state": standing(about.get(e.id, [])), "events": [_event_out(v) for v in about.get(e.id, [])]}
                                                                     for e in entries[x.id][:SHOWN]]})
    return out


def summary(db, principal, project_id=None) -> dict:
    """Simulated and recorded units are never added together: an organization has one kind only, and the answer names it."""
    rows = [x for x in book(db, principal, project_id) if x["state"] == "ACCEPTED"]
    return {"nature": NATURE[cs.data_origin(db, principal)], "unit": "tCO2e", "blocks": len(rows), **{k: sum(x[k] for x in rows) for k in ("quantity", "left_quantity", "waiting_quantity", "retired_quantity", "cancelled_quantity", "transferred_quantity", "reversed_quantity")}}


def check(db, principal) -> list:
    """Look at every block again: the parts must add up to the whole, whatever happened to the rows."""
    out = []
    for x in book(db, principal):
        if x["state"] != "ACCEPTED":
            continue
        parts = x["left_quantity"] + x["waiting_quantity"] + x["retired_quantity"] + x["cancelled_quantity"] + x["transferred_quantity"]
        if parts != x["quantity"] or x["quantity"] != x["last_no"] - x["first_no"] + 1:
            out.append(ci.finding("BLOCK_DOES_NOT_ADD_UP", ci.BLOCKS, x["id"], parts=parts, quantity=x["quantity"]))
    return out
