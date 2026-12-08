"""Schema verification script for StyleSense SQLite3 models and Alembic migrations."""

from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from app.config import BACKEND_DIR, settings
from app.database import engine

EXPECTED_TABLES: dict[str, dict[str, object]] = {
    "users": {
        "pk": ["id"],
        "fks": [],
        "unique_cols": [("email",)],
    },
    "style_dna": {
        "pk": ["id"],
        "fks": ["users"],
        "unique_cols": [("user_id",)],
    },
    "aesthetics": {
        "pk": ["id"],
        "fks": [],
        "unique_cols": [("name",)],
    },
    "user_aesthetics": {
        "pk": ["user_id", "aesthetic_id"],
        "fks": ["users", "aesthetics"],
        "unique_cols": [],
    },
    "body_analyses": {
        "pk": ["id"],
        "fks": ["users"],
        "unique_cols": [],
        "checks": ["photo_requires_consent"],
    },
    "brands": {
        "pk": ["id"],
        "fks": [],
        "unique_cols": [("name",)],
    },
    "user_brands": {
        "pk": ["user_id", "brand_id"],
        "fks": ["users", "brands"],
        "unique_cols": [],
    },
    "preferences": {
        "pk": ["id"],
        "fks": ["users"],
        "unique_cols": [("user_id",)],
        "checks": ["budget_min_nonnegative", "budget_max_nonnegative", "budget_range_valid"],
    },
    "clothing_items": {
        "pk": ["id"],
        "fks": ["users", "brands"],
        "unique_cols": [("id", "user_id")],
    },
    "outfits": {
        "pk": ["id"],
        "fks": ["users"],
        "unique_cols": [("id", "user_id")],
    },
    "outfit_items": {
        "pk": ["outfit_id", "clothing_item_id"],
        "fks": ["outfits", "clothing_items"],
        "unique_cols": [],
    },
    "outfit_feedback": {
        "pk": ["id"],
        "fks": ["users", "outfits"],
        "unique_cols": [("user_id", "outfit_id")],
        "checks": ["rating_range"],
    },
    "conversations": {
        "pk": ["id"],
        "fks": ["users"],
        "unique_cols": [],
    },
    "messages": {
        "pk": ["id"],
        "fks": ["conversations"],
        "unique_cols": [],
        "checks": ["role_valid"],
    },
    "products": {
        "pk": ["id"],
        "fks": ["brands"],
        "unique_cols": [("product_url",)],
        "checks": ["price_nonnegative"],
    },
    "wishlist_items": {
        "pk": ["user_id", "product_id"],
        "fks": ["users", "products"],
        "unique_cols": [],
    },
    "saved_shopping_concepts": {
        "pk": ["id"],
        "fks": ["users"],
        "unique_cols": [("user_id", "concept_key")],
        "checks": [
            "saved_concept_priority_valid",
            "saved_concept_budget_min_nonnegative",
            "saved_concept_budget_max_nonnegative",
        ],
    },
    "calendar_events": {
        "pk": ["id"],
        "fks": ["users", "outfits"],
        "unique_cols": [],
    },
    "knowledge_documents": {
        "pk": ["id"],
        "fks": ["users"],
        "unique_cols": [],
        "checks": ["status_valid"],
    },
    "knowledge_chunks": {
        "pk": ["id"],
        "fks": ["knowledge_documents"],
        "unique_cols": [("document_id", "chunk_index"), ("index_namespace", "vector_id")],
        "checks": ["chunk_index_nonnegative", "vector_id_nonnegative"],
    },
}


def _print_result(label: str, passed: bool, detail: str) -> bool:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {label}: {detail}")
    return passed


def run_schema_verification() -> int:
    """Inspect the configured SQLite database and verify all Phase 2 requirements."""
    results: list[bool] = []
    db_path = settings.database_path
    results.append(
        _print_result(
            "Database file exists",
            db_path is not None and db_path.exists(),
            str(db_path),
        )
    )
    if db_path is None or not db_path.exists():
        return 1

    inspector = inspect(engine)
    all_tables = sorted(inspector.get_table_names())
    has_alembic_version = "alembic_version" in all_tables
    app_tables = sorted(t for t in all_tables if t != "alembic_version")

    expected_names = sorted(EXPECTED_TABLES.keys())
    missing_tables = sorted(set(expected_names) - set(app_tables))
    unexpected_tables = sorted(set(app_tables) - set(expected_names))

    results.append(
        _print_result(
            "Alembic version table",
            has_alembic_version,
            "alembic_version present" if has_alembic_version else "alembic_version missing",
        )
    )
    results.append(
        _print_result(
            "Application table count",
            len(app_tables) == len(expected_names) and not missing_tables and not unexpected_tables,
            f"found={len(app_tables)}/{len(expected_names)}, missing={missing_tables}, unexpected={unexpected_tables}",
        )
    )

    print("\nApplication tables and column counts:")
    for table_name in app_tables:
        columns = inspector.get_columns(table_name)
        print(f"  - {table_name}: {len(columns)} columns")

    pk_failures: list[str] = []
    fk_failures: list[str] = []
    uq_failures: list[str] = []
    ck_failures: list[str] = []

    for table_name, spec in EXPECTED_TABLES.items():
        if table_name not in app_tables:
            continue

        pk_cols = inspector.get_pk_constraint(table_name).get("constrained_columns", [])
        if pk_cols != spec["pk"]:
            pk_failures.append(f"{table_name} (expected {spec['pk']}, got {pk_cols})")

        actual_fk_targets = {fk["referred_table"] for fk in inspector.get_foreign_keys(table_name)}
        for expected_fk in spec["fks"]:  # type: ignore[attr-defined]
            if expected_fk not in actual_fk_targets:
                fk_failures.append(f"{table_name} -> {expected_fk}")

        actual_unique_sets = {
            tuple(uc["column_names"])
            for uc in inspector.get_unique_constraints(table_name)
        } | {
            tuple(idx["column_names"])
            for idx in inspector.get_indexes(table_name)
            if idx.get("unique")
        }
        for expected_uq in spec["unique_cols"]:  # type: ignore[attr-defined]
            if expected_uq not in actual_unique_sets:
                uq_failures.append(f"{table_name}{expected_uq}")

        expected_checks = spec.get("checks", [])
        if expected_checks:
            actual_check_names = {
                ck.get("name") or "" for ck in inspector.get_check_constraints(table_name)
            }
            for check_suffix in expected_checks:  # type: ignore[attr-defined]
                if not any(check_suffix in name for name in actual_check_names):
                    ck_failures.append(f"{table_name}.{check_suffix}")

    results.append(
        _print_result(
            "Primary keys",
            not pk_failures,
            "All 19 primary keys verified" if not pk_failures else f"Mismatches: {pk_failures}",
        )
    )
    results.append(
        _print_result(
            "Foreign keys",
            not fk_failures,
            "All expected foreign key targets verified" if not fk_failures else f"Missing: {fk_failures}",
        )
    )
    results.append(
        _print_result(
            "Unique constraints",
            not uq_failures,
            "All unique constraints verified" if not uq_failures else f"Missing: {uq_failures}",
        )
    )
    results.append(
        _print_result(
            "Check constraints",
            not ck_failures,
            "All check constraints verified" if not ck_failures else f"Missing: {ck_failures}",
        )
    )

    with engine.connect() as conn:
        fk_violations = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
        results.append(
            _print_result(
                "PRAGMA foreign_key_check",
                len(fk_violations) == 0,
                "0 violations" if not fk_violations else f"{len(fk_violations)} violations",
            )
        )

        integrity = str(conn.execute(text("PRAGMA integrity_check")).scalar_one()).lower()
        results.append(
            _print_result(
                "PRAGMA integrity_check",
                integrity == "ok",
                f"PRAGMA integrity_check = {integrity}",
            )
        )

        applied_rev: str | None = None
        if has_alembic_version:
            applied_rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()

    alembic_ini: Path = BACKEND_DIR / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    script_dir = ScriptDirectory.from_config(alembic_cfg)
    head_rev = script_dir.get_current_head()

    results.append(
        _print_result(
            "Alembic revision matches head",
            applied_rev is not None and applied_rev == head_rev,
            f"applied={applied_rev}, head={head_rev}",
        )
    )

    print(f"\nSummary: {sum(results)}/{len(results)} schema checks passed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(run_schema_verification())
