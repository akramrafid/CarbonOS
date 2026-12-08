"""
Django system check enforcing single-owner database migration boundaries.

The 6 legacy `farmers_ai_*` carbon monitoring tables are owned authoritatively by
FastAPI/Alembic (`inference/carbon_migrations`). Django migrations after `0007_*`
must NEVER issue DDL operations on those 6 models.
"""
import ast
from pathlib import Path
from typing import Iterable, List, Optional

from django.core.checks import Error, register

FROZEN_FASTAPI_OWNED_MODELS = frozenset({
    "analysisjob",
    "carbonresult",
    "satellitelayer",
    "uploadedboundary",
    "carbonreport",
    "carbonalert",
})

DDL_OPERATION_NAMES = frozenset({
    "CreateModel",
    "DeleteModel",
    "RenameModel",
    "AlterModelTable",
    "AddField",
    "RemoveField",
    "AlterField",
    "RenameField",
    "AddIndex",
    "RemoveIndex",
    "AddConstraint",
    "RemoveConstraint",
    "AlterUniqueTogether",
    "AlterIndexTogether",
})


def _extract_migration_number(stem: str) -> Optional[int]:
    prefix = stem.split("_", 1)[0]
    return int(prefix) if prefix.isdigit() else None


def find_forbidden_django_migrations(migrations_dir: Path) -> List[str]:
    """Inspect migration files after 0007_* for forbidden DDL on FastAPI-owned models."""
    violations: List[str] = []
    if not migrations_dir.exists():
        return violations

    for path in sorted(migrations_dir.glob("*.py")):
        if path.name == "__init__.py":
            continue
        num = _extract_migration_number(path.stem)
        if num is None or num <= 7:
            continue

        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func_name = (
                node.func.attr
                if isinstance(node.func, ast.Attribute)
                else (node.func.id if isinstance(node.func, ast.Name) else None)
            )
            if func_name not in DDL_OPERATION_NAMES:
                continue
            for kw in node.keywords:
                if kw.arg in ("name", "model_name", "old_name", "new_name") and isinstance(kw.value, ast.Constant):
                    target = str(kw.value.value).strip().lower()
                    if target in FROZEN_FASTAPI_OWNED_MODELS:
                        violations.append(
                            f"{path.name}: forbidden Django {func_name} on FastAPI-owned model '{kw.value.value}'"
                        )
    return violations


@register()
def check_fastapi_table_ownership(app_configs=None, **kwargs) -> List[Error]:
    migrations_dir = Path(__file__).resolve().parent / "migrations"
    errors: List[Error] = []
    for msg in find_forbidden_django_migrations(migrations_dir):
        errors.append(
            Error(
                msg,
                hint=(
                    "The 6 carbon-monitoring tables are authoritatively owned by FastAPI/Alembic "
                    "in inference/carbon_migrations/. Do not add Django DDL migrations for them."
                ),
                id="farmers_ai.E001",
            )
        )
    return errors
