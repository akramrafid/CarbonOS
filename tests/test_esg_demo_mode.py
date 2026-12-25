"""
Tests for zero-friction no-login ephemeral ESG demo mode.
Verifies session provisioning, dual-control reviewer persona switching,
multi-tenant isolation between demo workspaces, reset functionality,
and rejection under protected access mode.
"""
import io
import os
import sys
import unittest
from itertools import groupby
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase


class TestEsgDemoMode(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        self._old_access_mode = os.environ.get("ESG_ACCESS_MODE")
        os.environ["ESG_ACCESS_MODE"] = "isolated_demo"

    def tearDown(self):
        super().tearDown()
        if self._old_access_mode is None:
            os.environ.pop("ESG_ACCESS_MODE", None)
        else:
            os.environ["ESG_ACCESS_MODE"] = self._old_access_mode

    def test_ledger_filters_search_and_order_cover_the_whole_period(self):
        """The filters above the ledger are answered by the service for every record, not for the page that is shown."""
        session = self.client.post("/api/esg/demo/session").json()
        headers = {"Authorization": f"Bearer {session['personas']['owner']['token']}"}

        def read(**params):
            res = self.client.get("/api/esg/activities", params={"limit": 200, **params}, headers=headers)
            self.assertEqual(res.status_code, 200, res.text)
            return res.json()

        everything = read()
        rows = everything["items"]
        diesel = [r["id"] for r in rows if r["activity_type"] == "diesel"]
        self.assertTrue(0 < len(diesel) < everything["total"])
        self.assertEqual({r["id"] for r in read(activity_type="diesel")["items"]}, set(diesel))
        self.assertEqual(read(activity_type="nonsense")["total"], 0)

        meter = next(r["meter_ref"] for r in rows if r["meter_ref"])
        found = read(q=meter.lower())
        self.assertEqual({r["id"] for r in found["items"]},
                         {r["id"] for r in rows if any(meter.lower() in str(r[k] or "").lower()
                                                       for k in ("meter_ref", "source_ref", "evidence_snippet"))})
        self.assertEqual(read(q="  ")["total"], everything["total"])
        self.assertEqual(read(q="%%%")["total"], 0)  # typed characters, not a pattern

        day = rows[len(rows) // 2]["activity_start"]
        self.assertEqual({r["id"] for r in read(active_from=day, active_to=day)["items"]},
                         {r["id"] for r in rows if r["activity_start"] <= day <= r["activity_end"]})

        first = read(sort="-date", limit=1)
        self.assertEqual(first["items"][0]["activity_start"], max(r["activity_start"] for r in rows))
        self.assertEqual(first["total"], everything["total"])
        self.assertNotEqual(read(sort="status")["items"][0]["status"], "APPROVED")
        by_quantity = read(sort="-quantity")["items"]
        # Each unit once, in whatever alphabet the database sorts by, and the largest quantity first inside it.
        groups = [(unit, [float(r["quantity"]) for r in group]) for unit, group in groupby(by_quantity, lambda r: r["unit"])]
        self.assertEqual(sorted(unit for unit, _ in groups), sorted({r["unit"] for r in rows}))
        self.assertTrue(all(values == sorted(values, reverse=True) for _, values in groups))
        pages = [r["id"] for offset in range(0, everything["total"], 50)
                 for r in read(sort="status", limit=50, offset=offset)["items"]]
        self.assertEqual(sorted(pages), sorted(r["id"] for r in rows))  # no record twice, none left out

        self.assertEqual(self.client.get("/api/esg/activities", params={"sort": "id"}, headers=headers).status_code, 422)
        other = self.client.post("/api/esg/demo/session").json()
        self.assertNotEqual(other["tenant_id"], session["tenant_id"])
        theirs = self.client.get("/api/esg/activities", params={"q": meter, "limit": 200},
                                 headers={"Authorization": f"Bearer {other['personas']['owner']['token']}"}).json()
        self.assertFalse({r["id"] for r in theirs["items"]} & {r["id"] for r in rows})  # search stays inside the tenant

    def test_demo_session_creation_and_seeding(self):
        """Zero-friction POST /api/esg/demo/session yields an isolated tenant with the fictional company."""
        res = self.client.post("/api/esg/demo/session")
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()

        self.assertTrue(data.get("is_demo"))
        self.assertTrue(data.get("access_token"))
        self.assertTrue(data.get("tenant_id"))
        self.assertIn("owner", data.get("personas", {}))
        self.assertIn("reviewer", data.get("personas", {}))
        self.assertIn("DEMO WORKSPACE", data.get("disclaimer", ""))

        owner_token = data["personas"]["owner"]["token"]
        headers = {"Authorization": f"Bearer {owner_token}"}

        # Verify organizations endpoint reflects demo membership with org_owner role
        orgs_res = self.client.get("/api/esg/organizations", headers=headers)
        self.assertEqual(orgs_res.status_code, 200)
        orgs = orgs_res.json()
        self.assertEqual(len(orgs), 1)
        self.assertEqual(orgs[0]["id"], data["tenant_id"])
        self.assertEqual(orgs[0]["role"], "org_owner")
        self.assertTrue(orgs[0]["is_demo"])

        # Verify seeded benchmark facilities
        fac_res = self.client.get("/api/esg/facilities", headers=headers)
        self.assertEqual(fac_res.status_code, 200)
        facilities = fac_res.json().get("items", [])
        self.assertEqual(sorted(f["name"] for f in facilities),
                         ["Shapla Dyeing Unit (fictional)", "Shapla Spinning Mill (fictional)"])
        self.assertEqual(data["organization_name"], "Shapla Textiles — Demonstration Only")

        # Verify seeded emission factors
        factor_res = self.client.get("/api/esg/factors", headers=headers)
        self.assertEqual(factor_res.status_code, 200)
        factors = factor_res.json().get("items", [])
        self.assertGreaterEqual(len(factors), 1)

        # Verify seeded activities (including pre-approved electricity and submitted diesel)
        act_res = self.client.get("/api/esg/activities?limit=200", headers=headers)
        self.assertEqual(act_res.status_code, 200)
        activities = act_res.json().get("items", [])
        self.assertGreaterEqual(len(activities), 2)
        statuses = [a["status"] for a in activities]
        self.assertIn("APPROVED", statuses)
        self.assertIn("SUBMITTED", statuses)

    def test_tenant_isolation_between_concurrent_demo_sessions(self):
        """Different demo sessions receive isolated tenants and cannot read each other's data."""
        res_a = self.client.post("/api/esg/demo/session")
        self.assertEqual(res_a.status_code, 200)
        session_a = res_a.json()

        res_b = self.client.post("/api/esg/demo/session")
        self.assertEqual(res_b.status_code, 200)
        session_b = res_b.json()

        self.assertNotEqual(session_a["tenant_id"], session_b["tenant_id"])

        headers_a = {"Authorization": f"Bearer {session_a['access_token']}"}
        headers_b = {"Authorization": f"Bearer {session_b['access_token']}"}

        fac_a = self.client.get("/api/esg/facilities", headers=headers_a).json().get("items", [])
        fac_b = self.client.get("/api/esg/facilities", headers=headers_b).json().get("items", [])

        fac_a_ids = {f["id"] for f in fac_a}
        fac_b_ids = {f["id"] for f in fac_b}
        self.assertTrue(fac_a_ids.isdisjoint(fac_b_ids), "Tenants must not share facility records")

        # Cross-tenant manipulation attempt using explicit header must be denied
        for f_id in fac_a_ids:
            hijack_attempt = self.client.get(
                f"/api/esg/facilities/{f_id}",
                headers={"Authorization": f"Bearer {session_b['access_token']}", "X-Organization-Id": session_a["tenant_id"]},
            )
            self.assertIn(hijack_attempt.status_code, (403, 404))

    def test_dual_control_reviewer_persona_approval(self):
        """
        Demo mode preserves segregation of duties: submitter cannot approve own record;
        switching to the reviewer persona allows valid approval without bypass.
        """
        res = self.client.post("/api/esg/demo/session")
        data = res.json()

        owner_token = data["personas"]["owner"]["token"]
        reviewer_token = data["personas"]["reviewer"]["token"]

        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        reviewer_headers = {"Authorization": f"Bearer {reviewer_token}"}

        # The reviewer is a different person with a reviewing role
        me_reviewer = self.client.get("/api/esg/me", headers=reviewer_headers).json()
        self.assertNotEqual(me_reviewer["sub"], data["personas"]["owner"]["sub"])

        orgs_reviewer = self.client.get("/api/esg/organizations", headers=reviewer_headers).json()
        self.assertEqual(orgs_reviewer[0]["role"], "sustainability_controller")

        # Find the submitted diesel record
        acts = self.client.get("/api/esg/activities?limit=200", headers=owner_headers).json().get("items", [])
        submitted_acts = [a for a in acts if a["status"] == "SUBMITTED"]
        self.assertTrue(submitted_acts, "Demo seed must include a submitted record for dual-control demo")
        target_act = submitted_acts[0]

        # 1. The person who made the record cannot approve it (403), by role and by separation of duties
        self.assertEqual(target_act["created_by"], data["personas"]["contributor"]["sub"])
        self_approve = self.client.post(
            f"/api/esg/activities/{target_act['id']}/approve",
            headers={"Authorization": f"Bearer {data['personas']['contributor']['token']}"},
        )
        self.assertEqual(self_approve.status_code, 403)

        # 2. Reviewer approves -> must succeed (200)
        reviewer_approve = self.client.post(
            f"/api/esg/activities/{target_act['id']}/approve",
            headers=reviewer_headers,
        )
        self.assertEqual(reviewer_approve.status_code, 200, reviewer_approve.text)
        approved_body = reviewer_approve.json()
        self.assertEqual(approved_body["status"], "APPROVED")
        self.assertEqual(approved_body["reviewed_by"], data["personas"]["reviewer"]["sub"])

    def test_demo_reset(self):
        """POST /api/esg/demo/reset cleans and re-seeds the tenant workspace."""
        res = self.client.post("/api/esg/demo/session")
        data = res.json()
        token = data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Query seeded legal entity
        entities = self.client.get("/api/esg/legal-entities", headers=headers).json().get("items", [])
        self.assertTrue(entities, "Seeded demo org must have a legal entity")
        entity_id = entities[0]["id"]

        # Add a custom facility
        post_fac = self.client.post(
            "/api/esg/facilities",
            json={
                "legal_entity_id": entity_id,
                "name": "Temporary Experimental Unit",
                "country": "BD",
                "grid_region": "BD-REB",
            },
            headers=headers,
        )
        self.assertEqual(post_fac.status_code, 201)
        temp_id = post_fac.json()["id"]

        # Call reset
        reset_res = self.client.post("/api/esg/demo/reset", headers=headers)
        self.assertEqual(reset_res.status_code, 200)
        reset_data = reset_res.json()
        self.assertEqual(reset_data["tenant_id"], data["tenant_id"])

        # Check facilities: temporary unit is gone, default seed is intact
        fac_after = self.client.get("/api/esg/facilities", headers=headers).json().get("items", [])
        fac_after_ids = [f["id"] for f in fac_after]
        self.assertNotIn(temp_id, fac_after_ids)
        self.assertGreaterEqual(len(fac_after), 1)

    def test_protected_mode_rejects_demo_endpoints(self):
        """When ESG_ACCESS_MODE is protected, demo endpoints are rejected with 403."""
        old_mode = os.environ.get("ESG_ACCESS_MODE")
        try:
            os.environ["ESG_ACCESS_MODE"] = "protected"
            res = self.client.post("/api/esg/demo/session")
            self.assertEqual(res.status_code, 403)
            self.assertIn("disabled", res.text.lower())
        finally:
            if old_mode is None:
                os.environ.pop("ESG_ACCESS_MODE", None)
            else:
                os.environ["ESG_ACCESS_MODE"] = old_mode

    def test_expired_demo_token_is_rejected(self):
        """Expired demo JWTs must be rejected with 401 across protected ESG routes."""
        from esg_rag.auth import mint_token

        expired = mint_token(sub="demo-expired", exp_seconds=-10, is_demo=True)
        headers = {"Authorization": f"Bearer {expired}"}
        for path in ("/api/esg/organizations", "/api/esg/activities"):
            res = self.client.get(path, headers=headers)
            self.assertEqual(res.status_code, 401, f"Expected 401 on {path}, got {res.status_code}")

    def test_new_workspaces_are_loaded_one_after_another(self):
        """Visitors who arrive together take turns; otherwise they starve every other write on SQLite."""
        import threading
        import time
        from esg_rag import demo
        loading, most, both_ready = [], [], threading.Barrier(3)

        def visitor():
            both_ready.wait(5)
            with demo.one_load_at_a_time(mock.MagicMock()):
                loading.append(1)
                most.append(len(loading))
                time.sleep(0.02)
                loading.pop()

        visitors = [threading.Thread(target=visitor) for _ in range(3)]
        for v in visitors:
            v.start()
        for v in visitors:
            v.join(5)
        self.assertEqual(most, [1, 1, 1])

    def test_a_run_of_visitors_costs_one_workspace_each(self):
        """While one is loaded, other visitors and the preparation for the next one wait. Nobody then loads what is already there."""
        import threading
        import time
        from esg_rag import demo
        self.addCleanup(demo._spare.clear)
        demo._spare.clear()
        loaded, given = [], []

        def load(db):
            time.sleep(0.05)
            loaded.append(1)
            return f"demo-{len(loaded)}", {}

        def visit():
            given.append(demo._take_spare(None) or demo._new_workspace(mock.MagicMock()))
            demo.prepare_spare()

        take = lambda db: demo._spare.pop() if demo._spare else None
        with mock.patch.object(demo, "_load", load), mock.patch.object(demo, "_take_spare", take), mock.patch.object(demo, "SessionLocal", mock.MagicMock()), \
                mock.patch.dict(os.environ, {"ESG_DEMO_PREPARE_NEXT": "true", "ESG_ACCESS_MODE": "isolated_demo"}):
            visitors = [threading.Thread(target=visit) for _ in range(6)]
            for v in visitors:
                v.start()
            for v in visitors:
                v.join(10)
        self.assertEqual(len({sub for sub, _ in given}), 6)
        self.assertLessEqual(len(loaded), 7)
        self.assertLessEqual(len(demo._spare), 1)

    def test_two_visitors_who_arrive_together_both_find_a_workspace_ready(self):
        from esg_rag import demo
        self.addCleanup(demo._spare.clear)
        for asked, kept in (("", 0), ("false", 0), ("-1", 0), ("true", 1), ("2", 2), ("900", 5)):
            demo._spare.clear()
            with mock.patch.object(demo, "_load", side_effect=lambda db: ("demo-x", {})) as load, mock.patch.object(demo, "SessionLocal", mock.MagicMock()), \
                    mock.patch.dict(os.environ, {"ESG_DEMO_PREPARE_NEXT": asked, "ESG_ACCESS_MODE": "isolated_demo"}):
                demo.prepare_spare()
                demo.prepare_spare()
            self.assertEqual((asked, len(demo._spare), load.call_count), (asked, kept, kept))

    def test_first_come_first_served_and_preparations_last(self):
        """A plain lock has no order: a visitor waited half a minute while the preparations for later visitors went first."""
        import threading
        import time
        from esg_rag import demo
        self.addCleanup(demo._spare.clear)
        demo._spare.clear()
        order = []

        def visitor(n):
            with demo.one_load_at_a_time(mock.MagicMock()):
                order.append(n)

        def wait_until(met):
            for _ in range(500):
                if met():
                    return
                time.sleep(0.01)
            self.fail("nobody came")

        with mock.patch.object(demo, "_load", side_effect=lambda db: order.append("prepared") or ("demo-x", {})), mock.patch.object(demo, "SessionLocal", mock.MagicMock()), \
                mock.patch.dict(os.environ, {"ESG_DEMO_PREPARE_NEXT": "true", "ESG_ACCESS_MODE": "isolated_demo"}):
            people = [threading.Thread(target=demo.prepare_spare)] + [threading.Thread(target=visitor, args=(n,)) for n in range(5)]
            with demo.one_load_at_a_time(mock.MagicMock()):
                people[0].start()
                for n, person in enumerate(people[1:]):
                    person.start()
                    wait_until(lambda: len(demo._turns) == n + 2)
            for person in people:
                person.join(5)
        self.assertEqual(order, [0, 1, 2, 3, 4, "prepared"])
        self.assertEqual(len(demo._turns), 0)

    def test_nothing_is_loaded_for_a_visitor_who_left_while_waiting(self):
        """Through the whole service: the layers around it must let the news of the lost connection pass."""
        import asyncio
        from esg_rag import demo
        self.addCleanup(demo._spare.clear)
        demo._spare.clear()
        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http", "path": "/api/esg/demo/session", "raw_path": b"/api/esg/demo/session",
                 "root_path": "", "query_string": b"", "headers": [], "client": ("127.0.0.9", 1), "server": ("testserver", 80)}
        news, sent = [{"type": "http.request", "body": b"", "more_body": False}], []

        async def receive():
            return news.pop() if news else {"type": "http.disconnect"}

        async def send(message):
            sent.append(message)

        with mock.patch.object(demo, "_load", side_effect=AssertionError("loaded for nobody")) as load:
            asyncio.run(self.client.app(scope, receive, send))
        load.assert_not_called()

    def test_a_prepared_workspace_goes_to_one_visitor_only(self):
        from esg_rag import demo
        from esg_rag.ratelimit import SlidingWindow
        limiter = mock.patch.object(demo, "_demo_session_limiter", SlidingWindow(limit=100, seconds=60.0))
        limiter.start()
        self.addCleanup(limiter.stop)
        own_database = mock.patch.object(demo, "SessionLocal", self.ServiceSession)
        own_database.start()
        self.addCleanup(own_database.stop)
        self.addCleanup(demo._spare.clear)
        demo._spare.clear()

        def start():
            res = self.client.post("/api/esg/demo/session")
            self.assertEqual(res.status_code, 200, res.text)
            return res.json()

        start()
        self.assertEqual(demo._spare, [], "without ESG_DEMO_PREPARE_NEXT nothing is prepared")
        with mock.patch.dict(os.environ, {"ESG_DEMO_PREPARE_NEXT": "true"}):
            first = start()
            sub, prepared = demo._spare[0]
            self.assertNotEqual(prepared["organization_id"], first["tenant_id"])
            with mock.patch.object(demo.demo_seed, "seed_demo_organization", side_effect=AssertionError("loaded while waiting")):
                second = start()  # the load that follows the answer fails here, and the visitor does not notice
            self.assertEqual(second["tenant_id"], prepared["organization_id"])
            self.assertTrue(second["personas"]["owner"]["sub"].startswith(sub))
            self.assertEqual(demo._spare, [])
            third = start()
        self.assertEqual(len({first["tenant_id"], second["tenant_id"], third["tenant_id"]}), 3)

        def owner(session):
            return {"Authorization": f"Bearer {session['personas']['owner']['token']}", "X-Organization-Id": session["tenant_id"]}

        self.assertEqual(self.client.get("/api/esg/activities", headers=owner(second)).json()["total"],
                         self.client.get("/api/esg/activities", headers=owner(first)).json()["total"])
        crossed = {**owner(second), "X-Organization-Id": third["tenant_id"]}
        self.assertIn(self.client.get("/api/esg/activities", headers=crossed).status_code, (403, 404))
        with mock.patch.dict(os.environ, {"ESG_ACCESS_MODE": "protected", "ESG_DEMO_PREPARE_NEXT": "true"}):
            demo._spare.clear()
            demo.prepare_spare()
        self.assertEqual(demo._spare, [])

    def test_expired_demo_session_is_renewed_without_losing_work(self):
        from esg_rag import demo
        from esg_rag.auth import mint_token
        from esg_rag.demo import TOKEN_SECONDS
        from esg_rag.ratelimit import SlidingWindow

        limiter = mock.patch.object(demo, "_demo_session_limiter", SlidingWindow(limit=100, seconds=60.0))
        limiter.start()
        self.addCleanup(limiter.stop)

        def renew(token):
            return self.client.post("/api/esg/demo/renew", headers={"Authorization": f"Bearer {token}"})

        session = self.client.post("/api/esg/demo/session").json()
        sub = session["personas"]["owner"]["sub"]
        expired = mint_token(sub=sub, exp_seconds=-60, is_demo=True)
        self.assertEqual(self.client.get("/api/esg/me", headers={"Authorization": f"Bearer {expired}"}).status_code, 401)
        res = renew(expired)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["tenant_id"], session["tenant_id"])
        fresh = {"Authorization": f"Bearer {res.json()['access_token']}"}
        self.assertGreater(len(self.client.get("/api/esg/activities", headers=fresh).json()["items"]), 0)

        # Too old, another person of the workspace, a real user, no such workspace, a forged signature.
        self.assertEqual(renew(mint_token(sub=sub, exp_seconds=-TOKEN_SECONDS - 60, is_demo=True)).status_code, 401)
        self.assertEqual(renew(mint_token(sub=f"{sub}-reviewer", exp_seconds=-60, is_demo=True)).status_code, 404)
        self.assertEqual(renew(mint_token(sub=sub, exp_seconds=-60, is_demo=False)).status_code, 403)
        self.assertEqual(renew(mint_token(sub="demo-none", exp_seconds=-60, is_demo=True)).status_code, 404)
        self.assertEqual(renew(expired[:-4] + "AAAA").status_code, 401)
        with mock.patch.dict(os.environ, {"ESG_ACCESS_MODE": "protected"}):
            self.assertEqual(renew(expired).status_code, 403)

    def test_demo_session_bootstrap_rate_limited(self):
        """POST /api/esg/demo/session enforces IP rate limit and returns 429 with Retry-After."""
        from esg_rag import demo as demo_mod
        from esg_rag.ratelimit import SlidingWindow

        with mock.patch.object(demo_mod, "_demo_session_limiter", SlidingWindow(limit=2, seconds=60.0)):
            r1 = self.client.post("/api/esg/demo/session")
            r2 = self.client.post("/api/esg/demo/session")
            r3 = self.client.post("/api/esg/demo/session")
        self.assertEqual([r1.status_code, r2.status_code, r3.status_code], [200, 200, 429])
        self.assertEqual(r3.headers.get("retry-after"), "60")

    def test_demo_snapshot_export_carries_demo_labels(self):
        """Locked demo snapshot JSON & CSV exports must carry unmistakable demo/not-assured notices."""
        from esg_rag.ledger import DEMO_EXPORT_NOTICE

        session_data = self.client.post("/api/esg/demo/session").json()
        owner_headers = {"Authorization": f"Bearer {session_data['personas']['owner']['token']}"}
        reviewer_headers = {"Authorization": f"Bearer {session_data['personas']['reviewer']['token']}"}
        period_id = session_data["seed_summary"]["periods"]["fy2526"]

        # Approve seeded SUBMITTED activity via the demo reviewer persona before locking
        acts = self.client.get("/api/esg/activities?limit=200", headers=owner_headers).json().get("items", [])
        for act in acts:
            if act["status"] == "SUBMITTED":
                app_res = self.client.post(f"/api/esg/activities/{act['id']}/approve", headers=reviewer_headers)
                self.assertEqual(app_res.status_code, 200, app_res.text)

        calc_res = self.client.post(f"/api/esg/periods/{period_id}/calculate", headers=owner_headers)
        self.assertEqual(calc_res.status_code, 201, calc_res.text)
        run_id = calc_res.json()["id"]

        lock_res = self.client.post(
            f"/api/esg/periods/{period_id}/lock",
            json={"calculation_run_id": run_id},
            headers=reviewer_headers,
        )
        self.assertEqual(lock_res.status_code, 201, lock_res.text)
        snap_id = lock_res.json()["id"]

        json_res = self.client.get(f"/api/esg/snapshots/{snap_id}/export?format=json", headers=owner_headers)
        self.assertEqual(json_res.status_code, 200, json_res.text)
        report = json_res.json()
        self.assertTrue(report["organization"]["is_demo"])
        self.assertEqual(report.get("demo_notice"), DEMO_EXPORT_NOTICE)
        self.assertIn("Not externally assured or verified.", report["disclaimers"][0])
        self.assertIn(DEMO_EXPORT_NOTICE, report["disclaimers"])

        csv_res = self.client.get(f"/api/esg/snapshots/{snap_id}/export?format=csv", headers=owner_headers)
        self.assertEqual(csv_res.status_code, 200, csv_res.text)
        self.assertTrue(csv_res.text.startswith(f"demo_notice,{DEMO_EXPORT_NOTICE}"))

    def test_demo_upload_quota_and_kill_switch(self):
        """Demo workspaces enforce upload kill-switch, file size limit, and per-org upload quota without affecting non-demo orgs."""
        session_data = self.client.post("/api/esg/demo/session").json()
        demo_headers = {"Authorization": f"Bearer {session_data['access_token']}"}
        fac_id = session_data["seed_summary"]["facilities"]["dyeing"]

        with mock.patch.dict(os.environ, {"ESG_DEMO_UPLOADS_ENABLED": "false"}):
            r_ingest = self.client.post(
                "/api/esg/ingest",
                files={"file": ("demo.txt", io.BytesIO(b"Electricity 10 kWh"), "text/plain")},
                data={"corpus": "tenant_docs"},
                headers=demo_headers,
            )
            self.assertEqual(r_ingest.status_code, 403)

            r_bill = self.client.post(
                "/api/esg/bills/upload",
                files={"file": ("bill.pdf", io.BytesIO(b"%PDF-1.4\n"), "application/pdf")},
                data={"facility_id": fac_id},
                headers=demo_headers,
            )
            self.assertEqual(r_bill.status_code, 403)

            r_real = self.upload("user-a", "real_doc.txt", b"Electricity 10 kWh")
            self.assertEqual(r_real.status_code, 200, r_real.text)

        with mock.patch.dict(os.environ, {"ESG_DEMO_UPLOADS_ENABLED": "true", "ESG_DEMO_MAX_UPLOAD_BYTES": "10"}):
            r_big = self.client.post(
                "/api/esg/ingest",
                files={"file": ("big.txt", io.BytesIO(b"12345678901"), "text/plain")},
                data={"corpus": "tenant_docs"},
                headers=demo_headers,
            )
            self.assertEqual(r_big.status_code, 413)

        with mock.patch.dict(os.environ, {"ESG_DEMO_UPLOADS_ENABLED": "true", "ESG_DEMO_MAX_UPLOADS_PER_ORG": "2"}):
            r_u1 = self.client.post(
                "/api/esg/ingest",
                files={"file": ("u1.txt", io.BytesIO(b"Electricity reading alpha 101 kWh"), "text/plain")},
                data={"corpus": "tenant_docs"},
                headers=demo_headers,
            )
            r_u2 = self.client.post(
                "/api/esg/ingest",
                files={"file": ("u2.txt", io.BytesIO(b"Electricity reading beta 202 kWh"), "text/plain")},
                data={"corpus": "tenant_docs"},
                headers=demo_headers,
            )
            r_u3 = self.client.post(
                "/api/esg/ingest",
                files={"file": ("u3.txt", io.BytesIO(b"Electricity reading gamma 303 kWh"), "text/plain")},
                data={"corpus": "tenant_docs"},
                headers=demo_headers,
            )
            self.assertEqual([r_u1.status_code, r_u2.status_code, r_u3.status_code], [200, 200, 429])

            r_real2 = self.upload("user-a", "real_doc_2.txt", b"Electricity reading delta 404 kWh")
            self.assertEqual(r_real2.status_code, 200, r_real2.text)

    def test_demo_llm_daily_cap_falls_back_to_retrieval_only(self):
        """Demo mode uses Gemini until daily cap is reached, then falls back cleanly to retrieval-only."""
        from esg_rag.generator import reset_demo_llm_counter

        session_data = self.client.post("/api/esg/demo/session").json()
        demo_headers = {"Authorization": f"Bearer {session_data['access_token']}"}
        up = self.client.post(
            "/api/esg/ingest",
            files={
                "file": (
                    "safety.txt",
                    io.BytesIO(b"Factory boiler safety policy requires pressure valve inspection every 30 days."),
                    "text/plain",
                )
            },
            data={"corpus": "tenant_docs"},
            headers=demo_headers,
        )
        self.assertEqual(up.status_code, 200, up.text)

        reset_demo_llm_counter()
        self.addCleanup(reset_demo_llm_counter)
        q_payload = {"query": "boiler pressure valve inspection", "corpus": "tenant_docs", "top_k": 3}

        with mock.patch.dict(os.environ, {"ESG_DEMO_LLM_ENABLED": "true", "ESG_DEMO_LLM_DAILY_CAP": "1"}), \
             mock.patch("esg_rag.generator.generate_answer_with_gemini", return_value=("Grounded Gemini synthesis [Source: safety.txt, Page 1]", "gemini-2.5-flash")) as mock_gem:
            q1 = self.client.post("/api/esg/query", json=q_payload, headers=demo_headers)
            q2 = self.client.post("/api/esg/query", json=q_payload, headers=demo_headers)

        self.assertEqual(q1.status_code, 200, q1.text)
        self.assertEqual(q2.status_code, 200, q2.text)
        self.assertEqual(q1.json()["model_used"], "gemini-2.5-flash")
        self.assertEqual(q2.json()["model_used"], "retrieval-only")
        self.assertEqual(mock_gem.call_count, 1)


if __name__ == "__main__":
    unittest.main()
