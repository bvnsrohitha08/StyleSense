"""Verification script for StyleSense SQLite3 database foundation."""

from __future__ import annotations

import platform
import sqlite3
import sys

import sqlalchemy
from sqlalchemy import text

from app.config import settings
from app.database import engine
from app.db.init_db import init_db


def _print_result(label: str, passed: bool, detail: str) -> bool:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {label}: {detail}")
    return passed


def run_verification() -> int:
    """Execute all Phase 1 database checks and return process exit code."""
    results: list[bool] = []

    python_version = platform.python_version()
    results.append(
        _print_result(
            "Python version",
            sys.version_info >= (3, 10),
            python_version,
        )
    )

    sqlite_version = sqlite3.sqlite_version
    results.append(
        _print_result(
            "SQLite version",
            bool(sqlite_version),
            sqlite_version,
        )
    )

    sqlalchemy_version = sqlalchemy.__version__
    results.append(
        _print_result(
            "SQLAlchemy version",
            sqlalchemy_version.startswith("2."),
            sqlalchemy_version,
        )
    )

    db_path = settings.database_path
    results.append(
        _print_result(
            "Resolved database path",
            db_path is not None and db_path.is_absolute(),
            str(db_path),
        )
    )

    try:
        initialized_path = init_db(engine)
        db_exists = initialized_path is not None and initialized_path.exists()
        results.append(
            _print_result(
                "Database connection",
                db_exists,
                f"Connected and verified file at {initialized_path}",
            )
        )
    except Exception as exc:  # pragma: no cover - defensive failure reporting
        results.append(_print_result("Database connection", False, str(exc)))
        return 1

    try:
        with engine.connect() as conn:
            select_one = conn.execute(text("SELECT 1")).scalar_one()
            results.append(
                _print_result(
                    "SELECT 1 execution",
                    select_one == 1,
                    f"Returned {select_one}",
                )
            )

            fk_status = conn.execute(text("PRAGMA foreign_keys")).scalar_one()
            results.append(
                _print_result(
                    "Foreign key enforcement",
                    fk_status == 1,
                    f"PRAGMA foreign_keys = {fk_status}",
                )
            )

            journal_mode = str(conn.execute(text("PRAGMA journal_mode")).scalar_one()).lower()
            results.append(
                _print_result(
                    "WAL journal mode",
                    journal_mode == "wal",
                    f"PRAGMA journal_mode = {journal_mode}",
                )
            )

            busy_timeout = conn.execute(text("PRAGMA busy_timeout")).scalar_one()
            results.append(
                _print_result(
                    "Busy timeout",
                    busy_timeout == settings.sqlite_busy_timeout_ms,
                    f"PRAGMA busy_timeout = {busy_timeout} ms (expected {settings.sqlite_busy_timeout_ms} ms)",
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
    except Exception as exc:  # pragma: no cover - defensive failure reporting
        results.append(_print_result("Database pragma & integrity checks", False, str(exc)))
        return 1

    all_passed = all(results)
    print(f"\nSummary: {sum(results)}/{len(results)} checks passed.")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(run_verification())
