"""Production-safe, idempotent static reference-data seeding for StyleSense.

Usage (from ``backend/``):
    python -m scripts.seed_reference_data

Seeds only shared fashion aesthetics and brand catalog entries using canonical
definitions from ``scripts.seed_database``. Permitted under ``APP_ENV=production``
and never inserts demonstration users, fake products, or sample user records.
"""

from __future__ import annotations

from collections import defaultdict
import sys

from sqlalchemy.orm import Session, sessionmaker

import app.db.model_registry  # noqa: F401
from app.database import SessionLocal
from app.services.database_service import transaction_scope
from scripts.seed_database import seed_curated_catalog, seed_reference_catalog


def run_reference_seed(
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> tuple[int, dict[str, dict[str, int]]]:
    """Seed canonical aesthetics, brands, and curated non-demo products inside a safe transaction."""
    counts: dict[str, dict[str, int]] = defaultdict(
        lambda: {"created": 0, "skipped": 0, "updated": 0}
    )
    factory = session_factory or SessionLocal
    db = factory()
    try:
        with transaction_scope(db):
            seed_reference_catalog(db, counts)
            seed_curated_catalog(db, counts)
    except Exception as exc:
        print(f"[ERROR] Reference-data seeding failed and rolled back: {exc}", file=sys.stderr)
        return 1, {}
    finally:
        db.close()

    return 0, {table: dict(stats) for table, stats in sorted(counts.items())}


def main() -> int:
    exit_code, counts = run_reference_seed()
    if exit_code == 0:
        print("Reference-data seeding completed (production-safe):")
        for table, stats in counts.items():
            print(
                f"  - {table}: created={stats['created']}, "
                f"skipped={stats['skipped']}, updated={stats['updated']}"
            )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
