"""
One organisation tries every record route of the API with another organisation's real ids (P00 C-07, P01 WP4).
The routes come from the running application, so a new route is tested as soon as it exists.
"""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase, pdf_page  # noqa: E402

from sqlalchemy import select  # noqa: E402
from esg_rag import demo, document_store  # noqa: E402
from esg_rag.database import EsgBase  # noqa: E402
from esg_rag.models import ESGMembership  # noqa: E402
from esg_rag.ratelimit import SlidingWindow  # noqa: E402

API = "/api/esg"
# Path parameter -> the table that its id comes from.
SOURCE = {
    "equipment_id": "esg_equipment", "event_id": "esg_equipment_event", "cert_id": "esg_gas_certificate",
    "instrument_id": "esg_contractual_instrument", "factor_id": "esg_emission_factor", "period_id": "esg_reporting_period",
    "run_id": "esg_calculation_run", "request_id": "esg_period_restatement_request", "snapshot_id": "esg_report_snapshot",
    "obs_id": "esg_metric_observation", "facility_id": "esg_facility", "ownership_id": "esg_facility_ownership",
    "bill_id": "esg_bill", "evidence_id": "esg_evidence_document", "supersedes_id": "esg_evidence_document", "value_id": "esg_bill_value", "member_id": "esg_membership", "inv_id": "esg_invitation",
    "legal_entity_id": "esg_legal_entity", "parameter_id": "esg_bill_parameter", "profile_id": "esg_bill_profile",
}
BY_ROUTE = {("rec_id", "activities"): "esg_activity_record", ("rec_id", "scope3-records"): "esg_scope3_record",
            ("row_id", "bill-parameters"): "esg_bill_parameter", ("row_id", "bill-profiles"): "esg_bill_profile"}
SOURCE.update(forecast_id="esg_climate_forecast", alert_id="esg_climate_alert", scenario_id="esg_decarb_scenario")
SOURCE.update(policy_id="esg_base_year_policy", change_id="esg_base_year_change", restatement_id="esg_base_year_restatement")
SOURCE.update(record_id="esg_compliance_record", link_id="esg_supplier_link", submission_id="esg_supplier_submission", decision_id="esg_supplier_decision",
              share_id="esg_supplier_share", document_id="esg_evidence_document")
BY_ROUTE["request_id", "suppliers"] = "esg_supplier_request"
BY_ROUTE["record_id", "geo"] = "esg_geo_record"
SOURCE.update(site_id="esg_geo_record", scene_id="esg_geo_record", before_id="esg_geo_record", after_id="esg_geo_record", confirm_id="esg_geo_record")
SOURCE.update(device_id="esg_device", gateway_id="esg_device", point_id="esg_meter_point", parent_id="esg_meter_point", subject_id="esg_meter_point", setting_id="esg_meter_setting",
              key_id="esg_device_key", calibration_id="esg_calibration", incident_id="esg_incident")
WORDS = {"framework_id": "gri-climate-2016", "requirement_id": "gri-302-3", "source_id": "sweep-source", "alert_action": "acknowledge", "page": "1", "action": "confirm", "framework": "GRI", "ref": "305-1", "decision": "approve"}
ELSEWHERE = {f"{API}/documents/{{document_id}}/chunks/{{chunk_id}}"}  # document store: see test_document_chunk below
WITHDRAWN = {f"{API}/periods/{{period_id}}/export/cbam"}  # answers 410 to everyone


def example(schema, defs, name=""):
    """The smallest body that satisfies a JSON schema, so that a refusal is about access and not about the form."""
    if "$ref" in schema:
        return example(defs[schema["$ref"].split("/")[-1]], defs, name)
    if {"anyOf", "allOf", "oneOf"} & set(schema):
        return example((schema.get("anyOf") or schema.get("allOf") or schema["oneOf"])[0], defs, name)
    if "const" in schema:
        return schema["const"]
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        return {k: example(v, defs, k) for k, v in schema.get("properties", {}).items() if k in schema.get("required", [])}
    if kind == "array":
        return [example(schema.get("items", {}), defs)] * schema.get("minItems", 0)
    if kind in ("integer", "number"):
        return schema.get("minimum", 1)
    if kind == "boolean":
        return True
    if schema.get("format") == "date" or name.endswith("_date"):
        return "2026-01-01"
    if schema.get("format") == "date-time":
        return "2026-01-01T00:00:00Z" if name != "end" else "2026-01-02T00:00:00Z"
    return "x" * max(schema.get("minLength", 0), 3)


class TestCrossTenantSweep(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        for patch in (
            mock.patch.dict(os.environ, {"ESG_ACCESS_MODE": "isolated_demo", "ESG_RETAIN_SOURCE_DOCUMENTS": "true",
                                         "ESG_DEMO_RUNTIME": "offline_local"}),
            mock.patch.object(document_store, "UPLOADS_DIR", Path(tempfile.mkdtemp(prefix="sweep-"))),
            mock.patch.object(demo, "_demo_session_limiter", SlidingWindow(limit=100, seconds=60.0)),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.owner = self.client.post(f"{API}/demo/session").json()
        self.other = self.client.post(f"{API}/demo/session").json()

    def rows(self, org):
        with self.Session() as db:  # in a fixed order: PostgreSQL returns rows in another one after new table statistics
            return {t.name: [dict(r) for r in db.execute(select(t).where(t.c.organization_id == org).order_by(*t.primary_key.columns)).mappings()]
                    for t in EsgBase.metadata.sorted_tables if "organization_id" in t.c}

    def both(self, session):
        """The records of a demonstration: its company, and what only the supplier's organization holds."""
        company, supplier = self.rows(session["organization_id"]), self.rows(session["personas"]["supplier"]["organization_id"])
        return {t: company[t] + [r for r in supplier[t] if t.startswith(("esg_supplier", "esg_evidence"))] for t in company}

    def as_(self, session, person):
        if person in session["personas"]:
            return {"Authorization": f"Bearer {session['personas'][person]['token']}"}
        with self.Session() as db:  # the steward has no token of their own in the demonstration
            sub = db.query(ESGMembership.user_sub).filter(ESGMembership.organization_id == session["organization_id"],
                                                          ESGMembership.role == "esg_admin").scalar()
        return {"Authorization": "Bearer " + demo.mint_token(sub=sub, exp_seconds=300, is_demo=True, email_verified=False)}

    def fill_empty_tables(self, mine):
        """Records that the demonstration dataset has no example of."""
        facility, h = mine["esg_facility"][0]["id"], self.as_(self.owner, "owner")
        locked = next(p["id"] for p in mine["esg_reporting_period"] if p["status"] == "LOCKED")
        opened = next(p["id"] for p in mine["esg_reporting_period"] if p["status"] == "OPEN")
        criteria = self.client.app.openapi()["components"]["schemas"]["ContractualInstrumentIn"]
        self.assertIn("quality_criteria", criteria["properties"])
        for path, body in (
            ("invitations", {"email": "a.person@example.com", "role": "auditor"}),
            (f"periods/{locked}/restatement-requests", {"reason": "sweep"}),
            (f"facilities/{facility}/ownership", {"effective_from": "2025-07-01"}),
            ("contractual-instruments", {
                "facility_id": facility, "period_id": opened, "instrument_type": "power_purchase_agreement",
                "instrument_ref": "sweep-1", "generation_market": "BD", "generation_start": "2025-07-01",
                "generation_end": "2025-12-31", "mwh": "1", "emission_rate_kg_per_kwh": "0",
                "applies_from": "2025-07-01", "applies_to": "2025-12-31", "quality_criteria": {}}),
        ):
            res = self.client.post(f"{API}/{path}", json=body, headers=h)
            self.assertIn(res.status_code, (200, 201), f"{path}: {res.text}")
            if path.endswith("ownership"):
                entry = res.json()["id"]
        steps = lambda method, path, person, body: self.client.request(method, f"{API}/{path}", json=body,
                                                                       headers=self.as_(self.owner, person)).json()["id"]
        policy = steps("PUT", "base-year-policy", "owner", {"base_year_period_id": locked})
        steps("POST", f"base-year-policy/versions/{policy}/approve", "steward", {})
        change = steps("POST", "base-year-changes", "owner", {
            "kind": "acquisition", "ownership_id": entry, "scope1_tco2e": "1", "scope2_tco2e": "1", "scope3_tco2e": "1",
            "reason": "sweep", "evidence_ref": "sweep"})
        steps("POST", f"base-year-changes/{change}/approve", "reviewer", {})
        steps("POST", "base-year-restatements", "owner", {"reason": "sweep"})
        steps("POST", "climate/forecasts", "owner", {"target": "activity:onsite_renewable_generation", "horizon": 1})
        plan = self.client.get(f"{API}/decarbonization/context", headers=h).json()["inputs"]
        scenario = steps("POST", "decarbonization/scenarios", "owner", {"name": "sweep", "plan": plan})
        steps("POST", f"decarbonization/scenarios/{scenario}/review", "reviewer", {"decision": "ASSUMPTIONS_CHECKED", "comment": "sweep"})
        self.assertGreater(self.client.post(f"{API}/climate/alerts/check", headers=h).json()["new"], 0)
        asked = self.client.get(f"{API}/compliance/demo-examples", headers=h).json()["request"]
        request = steps("POST", f"suppliers/links/{mine['esg_supplier_link'][0]['id']}/requests", "contributor", {**asked, "period_id": opened})
        documents = self.client.get(f"{API}/evidence-documents", headers=self.as_(self.owner, "supplier")).json()["items"]
        steps("POST", "suppliers/shares", "supplier", {"link_id": mine["esg_supplier_link"][0]["id"], "document_id": documents[0]["id"]})
        sent = steps("POST", f"suppliers/requests/{request}/submissions", "supplier", {"content": {"lines": [{"item": "reactive_dyes"}]}, "idempotency_key": "sweep-0001"})
        site, scene = (next(r["id"] for r in mine["esg_geo_record"] if r["kind"] == k) for k in ("SITE", "SCENE"))
        steps("POST", f"geo/records/{scene}/review", "reviewer", {"decision": "REVIEWED", "comment": "sweep"})
        steps("POST", f"geo/sites/{site}/field", "contributor", {"client_key": "sweep-0001", "record": {"type": "VISIT", "observed_on": "2026-01-01", "surveyor": "sweep"}})
        steps("POST", f"suppliers/submissions/{sent}/decision", "reviewer", {"decision": "INCOMPLETE", "comment": "sweep"})

        self.assertEqual(self.client.post(f"{API}/meters/simulation", json={"facility_id": facility}, headers=self.as_(self.owner, "contributor")).status_code, 201)
        self.assertGreater(self.client.post(f"{API}/meters/incidents/check", headers=h).json()["new"], 0)
        real = steps("POST", "meters/devices", "contributor", {"facility_id": facility, "origin": "PHYSICAL", "role": "GATEWAY", "name": "sweep", "maker": "sweep", "model": "sweep", "serial": "sweep"})
        steps("POST", f"meters/devices/{real}/calibrations", "contributor", {
            "calibrated_on": "2026-01-01", "valid_until": "2027-01-01", "laboratory": "sweep", "certificate_no": "sweep", "evidence_id": mine["esg_evidence_document"][0]["id"]})

    def test_no_route_reads_or_changes_another_organisation(self):
        self.fill_empty_tables(self.rows(self.owner["organization_id"]))
        mine = self.both(self.owner)
        ids = {t: [r["id"] for r in rows if "id" in r] for t, rows in mine.items()}  # a reading has no id of its own
        secret = {i for rows in ids.values() for i in rows if isinstance(i, str)}
        spec = self.client.app.openapi()
        defs = spec["components"]["schemas"]
        tried, problems = 0, []

        def table(param, path):
            return BY_ROUTE.get((param, path[len(API) + 1:].split("/")[0])) or SOURCE.get(param)

        def with_foreign_ids(schema, path):
            body = example(schema, defs)
            props = (defs[schema["$ref"].split("/")[-1]] if "$ref" in schema else schema).get("properties", {})
            hit = [k for k in props if table(k, path)]
            return {**body, **{k: ids[table(k, path)][0] for k in hit}}, hit

        for path, operations in spec["paths"].items():
            if not path.startswith(API) or path in ELSEWHERE | WITHDRAWN:
                continue
            for method, op in operations.items():
                params = re.findall(r"{(\w+)}", path)
                url, record = path, False
                for name in params:
                    if name in WORDS:
                        url = url.replace(f"{{{name}}}", WORDS[name])
                        continue
                    self.assertIsNotNone(table(name, path), f"{path}: say in SOURCE where {name} comes from")
                    url, record = url.replace(f"{{{name}}}", str(ids[table(name, path)][0])), True
                query = {q["name"]: ids[table(q["name"], path)][0] for q in op.get("parameters", [])
                         if q["in"] == "query" and table(q["name"], path)}
                choices = {q["name"]: example(q["schema"], defs, q["name"]) for q in op.get("parameters", []) if q["in"] == "query" and q.get("required")}
                content = op.get("requestBody", {}).get("content", {})
                body, hit = with_foreign_ids(content["application/json"]["schema"], path) if "application/json" in content else (None, [])
                if not (record or query or hit):
                    continue
                answers = []
                for person in ("owner", "reviewer", "supplier"):
                    files = {"file": ("sweep.pdf", pdf_page("Sweep"))} if "multipart/form-data" in content else None
                    res = self.client.request(method.upper(), url, params={**choices, **query}, json=body, files=files,
                                              headers=self.as_(self.other, person))
                    tried += 1
                    empty = res.status_code == 200 and (res.json() == [] or (res.json() or {}).get("items") == [])
                    answers.append("empty list" if empty else res.status_code)
                    if any(i in res.text for i in secret if i not in url and i not in str(body) and i not in str(query)):
                        problems.append(f"{method} {path} as {person}: answer holds another organisation's record")
                if record and not {404, "empty list"} & set(answers):
                    problems.append(f"{method} {path}: {answers}, expected 404 or an empty list")
                if hit and any(a in (200, 201) for a in answers):
                    problems.append(f"{method} {path}: accepted {hit} of another organisation")
        self.assertEqual(problems, [])
        self.assertGreater(tried, 100)
        self.assertEqual(self.both(self.owner), mine, "another organisation changed these records")
        kept = {t: r for t, r in self.both(self.other).items() if t != "esg_audit_event"}
        self.assertFalse([i for i in secret if i in str(kept)], "a record of this organisation points at another one")

    def test_document_chunk(self):
        h = self.as_(self.owner, "contributor")
        res = self.client.post(f"{API}/ingest", files={"file": ("note.txt", b"Private boiler note for the sweep test")},
                               data={"corpus": "tenant_docs"}, headers=h)
        self.assertEqual(res.status_code, 200, res.text)
        with self.Session() as db:
            from esg_rag.models import ESGChunk
            chunk = db.query(ESGChunk).order_by(ESGChunk.created_at.desc()).first()
            url = f"{API}/documents/{chunk.document_id}/chunks/{chunk.id}"
        self.assertEqual(self.client.get(url, headers=h).status_code, 200)
        self.assertEqual(self.client.get(url, headers=self.as_(self.other, "owner")).status_code, 404)


if __name__ == "__main__":
    unittest.main()
