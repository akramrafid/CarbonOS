"""Database ownership enforcement tests for the 6 legacy farmers_ai_* carbon tables (Task H)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "inference"))
sys.path.insert(0, str(ROOT / "backend"))

from carbon_monitoring.database import Base as CarbonBase  # noqa: E402
import carbon_monitoring.models  # noqa: F401, E402
from carbon_monitoring.table_ownership import (  # noqa: E402
    FASTAPI_OWNED_LEGACY_TABLES,
    verify_fastapi_owned_schema,
)
from farmers_ai.checks import find_forbidden_django_migrations  # noqa: E402


class DatabaseOwnershipEnforcementTests(unittest.TestCase):
    def test_all_carbon_monitoring_farmers_ai_tables_are_registered_as_fastapi_owned(self):
        carbon_legacy_tables = {
            name for name in CarbonBase.metadata.tables.keys() if name.startswith("farmers_ai_")
        }
        self.assertEqual(carbon_legacy_tables, set(FASTAPI_OWNED_LEGACY_TABLES.keys()))
        self.assertEqual(len(FASTAPI_OWNED_LEGACY_TABLES), 6)

    def test_no_django_migrations_after_0007_modify_fastapi_owned_tables(self):
        migrations_dir = ROOT / "backend" / "farmers_ai" / "migrations"
        violations = find_forbidden_django_migrations(migrations_dir)
        self.assertEqual(violations, [], f"Forbidden Django DDL on FastAPI-owned tables: {violations}")

    def test_django_migration_guard_detects_simulated_unauthorized_migration(self):
        with tempfile.TemporaryDirectory() as td:
            mig_dir = Path(td)
            (mig_dir / "0008_unauthorized_alter_analysisjob.py").write_text(
                "from django.db import migrations, models\n"
                "class Migration(migrations.Migration):\n"
                "    operations = [\n"
                "        migrations.AddField(model_name='analysisjob', name='rogue', field=models.TextField(null=True)),\n"
                "    ]\n",
                encoding="utf-8",
            )
            violations = find_forbidden_django_migrations(mig_dir)
            self.assertEqual(len(violations), 1)
            self.assertIn("analysisjob", violations[0].lower())

    def test_alembic_carbon_migrations_satisfy_fastapi_owned_table_contract(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / "carbon_ownership_check.sqlite3"
            url = f"sqlite:///{db_path}"
            old_url = os.environ.get("CARBON_DATABASE_URL")
            os.environ["CARBON_DATABASE_URL"] = url
            try:
                cfg = Config()
                cfg.set_main_option("script_location", str(ROOT / "inference" / "carbon_migrations"))
                cfg.set_main_option("sqlalchemy.url", url)
                command.upgrade(cfg, "head")
                engine = create_engine(url)
                try:
                    violations = verify_fastapi_owned_schema(engine)
                    self.assertEqual(violations, [])
                finally:
                    engine.dispose()
            finally:
                if old_url is None:
                    os.environ.pop("CARBON_DATABASE_URL", None)
                else:
                    os.environ["CARBON_DATABASE_URL"] = old_url


if __name__ == "__main__":
    unittest.main()
