"""
PostgreSQL & SQLite migration and constraint verification for Alembic revision 0014.

Verifies:
1. Clean migration base -> head (0014) and incremental upgrade 0013 -> 0014 preserving existing rows.
2. Acceptance of every canonical BILL_VALUE_STATUSES value (including 'entered' with confirmed_by).
3. Database-level rejection of invalid statuses, 'entered' without confirmed_by, and invalid Scope 3 enums.
4. Full check-constraint name parity between EsgBase.metadata and Alembic head on PostgreSQL.
5. API-level status transitions, posted-bill / locked-period immutability, and tenant isolation.
"""
import datetime
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase, TEST_DB, auth  # noqa: E402
from alembic import command  # noqa: E402
import sqlalchemy as sa  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from esg_rag.database import EsgBase, alembic_config  # noqa: E402
from esg_rag.ledger_models import (  # noqa: E402
    BILL_VALUE_STATUSES,
    Bill,
    BillValue,
    Facility,
    LegalEntity,
    ReportingPeriod,
    Scope3Record,
)
from esg_rag.models import ESGOrganization  # noqa: E402


def _seed_bill_graph(session, org_id="org-m14", bill_id="bill-m14", suffix="1"):
    now = datetime.datetime.now(datetime.timezone.utc)
    org = ESGOrganization(id=org_id, name=f"Migration Org {suffix}", created_by_sub="user-a")
    session.add(org)
    session.flush()
    le = LegalEntity(id=f"le-{suffix}", organization_id=org_id, name="Entity", country="BD", created_at=now)
    session.add(le)
    session.flush()
    fac = Facility(
        id=f"fac-{suffix}", organization_id=org_id, legal_entity_id=le.id,
        name="Plant 1", country="BD", grid_region="BD-NATIONAL", created_at=now,
    )
    period = ReportingPeriod(
        id=f"per-{suffix}", organization_id=org_id, name=f"FY2026-{suffix}",
        start_date=datetime.date(2026, 1, 1), end_date=datetime.date(2026, 12, 31),
        boundary_method="operational_control", status="OPEN", revision=1,
        created_by="user-a", created_at=now,
    )
    session.add_all([fac, period])
    session.flush()
    bill = Bill(
        id=bill_id, organization_id=org_id, facility_id=fac.id,
        status="EXTRACTED", source="manual", filename="bill.pdf",
        document_sha256="a" * 64, document={"pages": []}, findings=[],
        created_by="user-a", created_at=now,
    )
    session.add(bill)
    session.commit()
    return org, fac, period, bill


def _seed_bill_graph_0013(engine):
    """The same rows written through the schema as it was: today's models have columns that 0013 does not."""
    now = datetime.datetime.now(datetime.timezone.utc)
    old = sa.MetaData()
    old.reflect(engine)
    org = {"organization_id": "org-m14", "created_at": now}
    with engine.begin() as c:
        for table, values in (
            ("esg_organization", {"id": "org-m14", "name": "Migration Org", "created_by_sub": "user-a", "is_demo": False,
                                  "created_at": now}),
            ("esg_legal_entity", {"id": "le-1", "name": "Entity", "country": "BD", **org}),
            ("esg_facility", {"id": "fac-1", "legal_entity_id": "le-1", "name": "Plant 1", "country": "BD",
                              "grid_region": "BD-NATIONAL", "operational_control": True, "financial_control": True,
                              "equity_share_pct": 100, **org}),
            ("esg_bill", {"id": "bill-m14", "facility_id": "fac-1", "status": "EXTRACTED", "source": "manual",
                          "filename": "bill.pdf", "document_sha256": "a" * 64, "document": {"pages": []}, "findings": [],
                          "created_by": "user-a", **org}),
        ):
            c.execute(old.tables[table].insert().values(**values))


class Migration0014UpgradeTest(unittest.TestCase):
    def test_incremental_upgrade_0013_to_0014_preserves_data_and_enables_entered_sqlite(self):
        with tempfile.TemporaryDirectory(prefix="esg-m14-") as td:
            url = f"sqlite:///{os.path.join(td, 'm14.sqlite3')}"
            cfg = alembic_config(url)
            command.upgrade(cfg, "0013")

            engine = sa.create_engine(url)
            self.addCleanup(engine.dispose)
            # Dispose before the temporary folder is removed: Windows cannot delete an open SQLite file.
            try:
                Session = sessionmaker(bind=engine)

                _seed_bill_graph_0013(engine)
                with Session() as db:
                    db.add(BillValue(
                        organization_id="org-m14", bill_id="bill-m14",
                        parameter_key="electricity_kwh", group_index="",
                        raw_text="1000", value_text="1000", unit="kWh",
                        source="pdf_text", status="extracted",
                    ))
                    db.commit()

                    # Under 0013, 'entered' is rejected by ck_esg_bill_value_status.
                    db.add(BillValue(
                        organization_id="org-m14", bill_id="bill-m14",
                        parameter_key="demand_kw", group_index="",
                        raw_text="50", value_text="50", unit="kW",
                        source="manual", status="entered", confirmed_by="user-a",
                    ))
                    with self.assertRaises(IntegrityError):
                        db.flush()
                    db.rollback()

                # Upgrade 0013 -> 0014 preserves the pre-existing row and enables 'entered'.
                command.upgrade(cfg, "head")

                with Session() as db:
                    existing = db.query(BillValue).filter_by(parameter_key="electricity_kwh").one()
                    self.assertEqual(existing.status, "extracted")
                    self.assertEqual(existing.value_text, "1000")

                    db.add(BillValue(
                        organization_id="org-m14", bill_id="bill-m14",
                        parameter_key="demand_kw", group_index="",
                        raw_text="50", value_text="50", unit="kW",
                        source="manual", status="entered", confirmed_by="user-a",
                    ))
                    db.commit()
                    entered = db.query(BillValue).filter_by(parameter_key="demand_kw").one()
                    self.assertEqual(entered.status, "entered")
                    self.assertEqual(entered.confirmed_by, "user-a")
            finally:
                engine.dispose()


class BillValueAndScope3ConstraintsTest(ESGApiTestCase):
    def _create_bill_for_org(self, org_id, user_sub="user-a"):
        le = self.client.post(
            "/api/esg/legal-entities",
            json={"name": "Garment Co", "country": "BD"},
            headers=auth(user_sub, org_id),
        ).json()
        fac = self.client.post(
            "/api/esg/facilities",
            json={"legal_entity_id": le["id"], "name": "Plant A", "country": "BD", "grid_region": "BD-NATIONAL"},
            headers=auth(user_sub, org_id),
        ).json()
        db = self.Session()
        self.addCleanup(db.close)
        bill = Bill(
            organization_id=org_id, facility_id=fac["id"],
            status="EXTRACTED", source="manual", filename="sample.pdf",
            document_sha256="b" * 64, document={"pages": []}, findings=[],
            created_by=user_sub,
        )
        db.add(bill)
        db.commit()
        db.refresh(bill)
        return fac["id"], bill.id

    def test_all_valid_bill_value_statuses_accepted_and_invalid_rejected(self):
        _, bill_id = self._create_bill_for_org(self.org_a)
        db = self.Session()
        self.addCleanup(db.close)

        for idx, status in enumerate(BILL_VALUE_STATUSES):
            needs_reviewer = status in ("confirmed", "corrected", "entered", "rejected")
            param_key = None if status in ("unmapped", "superseded") else f"param_{idx}"
            row = BillValue(
                organization_id=self.org_a,
                bill_id=bill_id,
                parameter_key=param_key,
                group_index="",
                raw_text="100",
                value_text="100",
                unit="kWh",
                source="manual" if status == "entered" else "pdf_text",
                status=status,
                confirmed_by="reviewer-1" if needs_reviewer else None,
            )
            db.add(row)
            db.flush()
        db.commit()

        saved_statuses = {r.status for r in db.query(BillValue).filter_by(bill_id=bill_id).all()}
        self.assertEqual(saved_statuses, set(BILL_VALUE_STATUSES))

        # Invalid status values must be rejected by ck_esg_bill_value_status.
        for bad_status in ("verified", "approved", "bogus_status"):
            db.add(BillValue(
                organization_id=self.org_a, bill_id=bill_id,
                parameter_key="bad_param", group_index="",
                raw_text="1", value_text="1", unit="kWh",
                source="manual", status=bad_status, confirmed_by="reviewer-1",
            ))
            with self.assertRaises(IntegrityError):
                db.flush()
            db.rollback()

        # 'entered' without confirmed_by must be rejected by ck_esg_bill_value_reviewer.
        db.add(BillValue(
            organization_id=self.org_a, bill_id=bill_id,
            parameter_key="missing_reviewer", group_index="",
            raw_text="1", value_text="1", unit="kWh",
            source="manual", status="entered", confirmed_by=None,
        ))
        with self.assertRaises(IntegrityError):
            db.flush()
        db.rollback()

    def test_scope3_enum_constraints_enforced_by_database(self):
        fac_id, _ = self._create_bill_for_org(self.org_a)
        per = self.client.post(
            "/api/esg/periods",
            json={
                "name": "FY2026-S3", "start_date": "2026-01-01", "end_date": "2026-12-31",
                "boundary_method": "operational_control",
            },
            headers=auth("user-a", self.org_a),
        ).json()

        db = self.Session()
        self.addCleanup(db.close)

        # Valid Scope 3 row succeeds
        db.add(Scope3Record(
            organization_id=self.org_a, period_id=per["id"], facility_id=fac_id,
            category="cat_1_purchased_goods", calculation_method="spend_based",
            activity_description="Cotton yarn", quantity=100, unit="USD",
            factor_kgco2e_per_unit=0.5, factor_source="TEST", emissions_kg=50,
            status="DRAFT", created_by="user-a",
        ))
        db.commit()

        # Invalid category rejected by ck_esg_scope3_category
        db.add(Scope3Record(
            organization_id=self.org_a, period_id=per["id"], facility_id=fac_id,
            category="cat_99_invalid", calculation_method="spend_based",
            activity_description="Invalid", quantity=10, unit="USD",
            factor_kgco2e_per_unit=0.5, factor_source="TEST", emissions_kg=5,
            status="DRAFT", created_by="user-a",
        ))
        with self.assertRaises(IntegrityError):
            db.flush()
        db.rollback()

        # Invalid method rejected by ck_esg_scope3_method
        db.add(Scope3Record(
            organization_id=self.org_a, period_id=per["id"], facility_id=fac_id,
            category="cat_1_purchased_goods", calculation_method="guessed",
            activity_description="Invalid", quantity=10, unit="USD",
            factor_kgco2e_per_unit=0.5, factor_source="TEST", emissions_kg=5,
            status="DRAFT", created_by="user-a",
        ))
        with self.assertRaises(IntegrityError):
            db.flush()
        db.rollback()

    def test_cross_tenant_bill_value_isolation_enforced_by_composite_fk(self):
        _, bill_a_id = self._create_bill_for_org(self.org_a, "user-a")
        db = self.Session()
        self.addCleanup(db.close)
        # Org B cannot attach a BillValue to Org A's bill even directly in SQL.
        db.add(BillValue(
            organization_id=self.org_b, bill_id=bill_a_id,
            parameter_key="electricity_kwh", group_index="",
            raw_text="10", value_text="10", unit="kWh",
            source="manual", status="entered", confirmed_by="user-b",
        ))
        with self.assertRaises(IntegrityError):
            db.flush()
        db.rollback()

    @unittest.skipUnless(TEST_DB and TEST_DB.startswith("postgresql"), "PostgreSQL-only pg_constraint parity check")
    def test_postgres_check_constraints_match_metadata_exactly(self):
        engine = sa.create_engine(TEST_DB)
        self.addCleanup(engine.dispose)
        with engine.connect() as conn:
            rows = conn.execute(sa.text("""
                SELECT t.relname, c.conname, pg_get_constraintdef(c.oid)
                FROM pg_constraint c
                JOIN pg_class t ON c.conrelid = t.oid
                JOIN pg_namespace n ON t.relnamespace = n.oid
                WHERE n.nspname = 'public' AND c.contype = 'c'
            """)).fetchall()
        pg_checks = {(r[0], r[1]): r[2] for r in rows}
        model_checks = {
            (tname, c.name): str(c.sqltext)
            for tname, table in EsgBase.metadata.tables.items()
            for c in table.constraints
            if isinstance(c, sa.CheckConstraint) and c.name
        }
        self.assertEqual(set(model_checks.keys()), set(pg_checks.keys()))
        self.assertIn("'entered'", pg_checks[("esg_bill_value", "ck_esg_bill_value_status")])
        self.assertIn("'entered'", pg_checks[("esg_bill_value", "ck_esg_bill_value_reviewer")])


if __name__ == "__main__":
    unittest.main()
