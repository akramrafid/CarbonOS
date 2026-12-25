"""
Prices that somebody read in a named source and typed in, and what-if calculations with stated assumptions.

There is no price in this program, no connection to a market and no function that buys or sells. Without an accepted observation the
answer is "unavailable". An address is stored as text and never opened.
"""
from collections import defaultdict
from decimal import Decimal as D

from . import carbon_market as cm
from .carbon_service import _all, brief, by_subject, newest, project_of, save, standing, whole
from .carbon_tables import CarbonEvent, CarbonRecord
from .evidence_service import CodedError
from .ledger import _get, _need
from .ledger_models import _now

NOTICE = "Observations typed in by people of this organization with their source. No live price, no offer and no advice."


def observe(db, principal, data) -> CarbonRecord:
    _need(principal, "write")
    whole(principal)
    if data["observed_on"] > _now().date():
        raise CodedError(422, "DATE_NOT_POSSIBLE", "The day lies in the future")
    price = cm.per_tonne(D(data["price"]), data["unit"])
    fx = data.get("fx")
    if fx:
        if fx["currency"] == data["currency"]:
            raise CodedError(422, "SAME_CURRENCY", "The exchange rate leads to the same currency")
        converted = cm.convert(price, D(fx["rate"]))
    content = {**data, "price_t": format(price, "f"), "converted_t": format(converted, "f") if fx else None}
    return save(db, principal, None, "PRICE", f"{data['programme']} {data['category']} {data['observed_on']}", content, client_key=data.pop("client_key", None))


def market(db, principal) -> dict:
    """Every observation, and a summary of the accepted ones. Different programmes, kinds, vintages, bases and currencies are never mixed."""
    _need(principal, "read")
    whole(principal)
    rows = newest(_all(db, principal, CarbonRecord, kind="PRICE").all())
    about = by_subject(_all(db, principal, CarbonEvent).filter(CarbonEvent.subject_id.in_([r.id for r in rows])).order_by(CarbonEvent.created_at).all())
    accepted = [{**r.content, "price_t": D(r.content["price_t"])} for r in rows if standing(about.get(r.id, [])) == "ACCEPTED"]
    today = _now().date().isoformat()
    history = defaultdict(list)
    for x in sorted(accepted, key=lambda x: x["observed_on"]):
        history["|".join(str(x[k]) for k in ("currency", "programme", "category", "vintage", "basis"))].append({"observed_on": x["observed_on"], "price_t": cm.money(x["price_t"])})
    return {"notice": NOTICE, "state": "OBSERVATIONS" if accepted else "UNAVAILABLE", "live": False, "today": today, "demonstration": bool(principal.is_demo),
            "groups": [{**g, **{k: cm.money(g[k]) for k in ("low", "middle", "high")}, "history": history["|".join(g[k] for k in ("currency", "programme", "category", "vintage", "basis"))]} for g in cm.summary(accepted)],
            "observations": [{**brief(r, about.get(r.id, [])), "content": r.content} for r in rows]}


def _calculate(data) -> dict:
    x = {k: D(data[k]) for k in cm.INPUTS}
    try:
        r = cm.scenario(x, data["years"], D(data["discount_pct"]), D(data["first_cost"]), D(data["spread_pct"]))
    except ValueError:
        raise CodedError(422, "ASSUMPTION_OUT_OF_RANGE", "An assumption is missing, negative or out of range") from None
    return {"nature": r["nature"], "currency": data["currency"], "result": cm.money(r["result"]), "break_even_price": cm.money(r["break_even_price"]), "yearly": [{"year": y["year"], "value": cm.money(y["value"])} for y in r["yearly"]],
            "sensitivity": [{"input": b["input"], **{k: cm.money(b[k]) for k in ("low", "high", "span")}} for b in r["sensitivity"]]}


def _priced(db, principal, data) -> dict:
    """The price is an assumption, or it is taken from one accepted observation. It cannot be both."""
    if not data.get("price_id"):
        return {**data, "price_source": "ASSUMPTION"}
    r = _get(db, CarbonRecord, principal, data["price_id"])
    if r.kind != "PRICE" or standing(_all(db, principal, CarbonEvent, subject_id=r.id).all()) != "ACCEPTED":
        raise CodedError(422, "PRICE_NOT_ACCEPTED", "Choose an accepted observation")
    return {**data, "price": r.content["price_t"], "currency": r.content["currency"], "price_source": "OBSERVATION"}


def calculate(db, principal, data) -> dict:
    _need(principal, "read")
    whole(principal)
    data = _priced(db, principal, data)
    return {"assumptions": data, **_calculate(data)}


def keep(db, principal, project_id, name, data, client_key=None) -> CarbonRecord:
    """A scenario beside a project. It changes no record, no unit and no report."""
    whole(principal)
    p = project_of(db, principal, project_id)
    return save(db, principal, p, "SCENARIO", name, calculate(db, principal, data), client_key=client_key)
