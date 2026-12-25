"""
Database setup for the ESG service.

Two metadata sets share one engine:
* `Base` (carbon_monitoring) — legacy RAG tables, created with create_all alongside satellite MRV.
* `EsgBase` — tenancy and accounting ledger tables, owned by Alembic migrations in
  inference/esg_migrations (version table `esg_alembic_version`). Never created with create_all
  outside tests, so schema changes are reviewed and reproducible.
"""
import os
import sys

from fastapi import HTTPException
from sqlalchemy import event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base, sessionmaker
from carbon_monitoring.database import engine, Base

EsgBase = declarative_base()

# Share the same engine — tables live in the same DB
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@event.listens_for(Engine, "handle_error")
def _text_that_cannot_be_stored(context):
    """A null character or half of a surrogate pair, in whatever field or address: PostgreSQL has no place for it. This is a mistake of the
    request (422) and not of the service (500), for every route at once."""
    e = context.original_exception
    if isinstance(e, UnicodeEncodeError) or (isinstance(e, ValueError) and "NUL" in str(e)) or type(e).__name__ == "UntranslatableCharacter":
        raise HTTPException(422, "The text contains a character that cannot be stored", headers={"X-Error-Code": "TEXT_NOT_STORABLE"})


MIGRATIONS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "esg_migrations")


def alembic_config(url: str = None):
    from alembic.config import Config
    cfg = Config()
    cfg.set_main_option("script_location", MIGRATIONS_DIR)
    url = url or engine.url.render_as_string(hide_password=False)
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def upgrade(url: str = None):
    from alembic import command
    command.upgrade(alembic_config(url), "head")


def _head() -> str:
    from alembic.script import ScriptDirectory
    return ScriptDirectory.from_config(alembic_config()).get_current_head()


def schema_problem(connection):
    """Why the database schema does not fit this code, or None."""
    if not inspect(connection).has_table("esg_alembic_version"):
        return "the ESG tables do not exist"
    found = connection.execute(text("SELECT version_num FROM esg_alembic_version")).scalar()
    return None if found == _head() else f"the schema is at revision {found}, this code needs {_head()}"


def _may_migrate(connection) -> bool:
    """False when the tables belong to another role: then a separate migration role is in use."""
    if connection.dialect.name != "postgresql" or not inspect(connection).has_table("esg_alembic_version"):
        return True
    return bool(connection.execute(text("SELECT pg_has_role(current_user, relowner, 'MEMBER') FROM pg_class "
                                        "WHERE oid = 'esg_alembic_version'::regclass")).scalar())


def migrate(app_role: str = None, dmrv: bool = False):
    """Create or upgrade the tables, then give the service's role exactly the rights it needs. `dmrv` adds the satellite
    tables, which only the full service (main.py) uses: rows, no schema change, and no row-level security."""
    from . import models as _models, tenancy  # noqa: F401
    if dmrv:
        from carbon_monitoring import database as carbon, models as _carbon_models  # noqa: F401
        carbon.upgrade(engine.url.render_as_string(hide_password=False))
    Base.metadata.create_all(bind=engine)
    upgrade()
    if engine.dialect.name != "postgresql":
        return
    role = app_role or os.getenv("ESG_APP_DB_ROLE", tenancy.APP_ROLE)
    with engine.begin() as connection:
        if connection.execute(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role}).scalar():
            for sql in tenancy.grant_ddl(role) + (tenancy.dmrv_grant_ddl(Base.metadata.tables, role) if dmrv else []):
                connection.execute(text(sql))


def init_db():
    """Prepare the database at service start. Production, or a role that does not own the tables, never migrates here:
    the schema must already fit, and the role must be one that row-level security applies to."""
    from . import tenancy
    production = os.getenv("ESG_ENV") == "production"
    with engine.connect() as connection:
        if production:
            tenancy.check_runtime_role(connection)
        if production or not _may_migrate(connection):
            problem = schema_problem(connection)
            if problem:
                raise RuntimeError(f"Run `python -m esg_rag.database` with the migration role first: {problem}")
            return
    migrate()


def get_db():
    """FastAPI dependency — yields a transactional session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


if __name__ == "__main__":  # DATABASE_URL names the migration role: scripts/db/create_roles.sql
    from esg_rag.database import migrate as _migrate  # the imported module, not this __main__ copy
    _migrate(dmrv="--with-dmrv" in sys.argv[1:])
    print("ESG schema is up to date")
