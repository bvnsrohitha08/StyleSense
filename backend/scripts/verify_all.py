"""Consolidated database verification orchestrator for StyleSense."""

from __future__ import annotations

import subprocess
import sys

from app.ai.rag.contracts import is_faiss_available
from scripts.verify_ai_database import run_ai_database_verification
from scripts.verify_api import run_api_verification
from scripts.verify_crud import run_crud_verification
from scripts.verify_database import run_verification as run_foundation_verification
from scripts.verify_schema import run_schema_verification


def _run_subprocess(label: str, args: list[str]) -> bool:
    print(f"\n=== {label} ===")
    completed = subprocess.run([sys.executable, *args], check=False)
    passed = completed.returncode == 0
    print(f"[{'PASS' if passed else 'FAIL'}] {label} (exit={completed.returncode})")
    return passed


def _run_callable(label: str, fn: object) -> bool:
    print(f"\n=== {label} ===")
    code = int(fn())  # type: ignore[operator]
    passed = code == 0
    print(f"[{'PASS' if passed else 'FAIL'}] {label} (exit={code})")
    return passed


def run_all() -> int:
    """Execute all required database checks and report optional external AI status."""
    outcomes: list[tuple[str, str]] = []

    checks: list[tuple[str, str, object]] = [
        ("1. Database foundation verification", "callable", run_foundation_verification),
        ("2. Database schema verification", "callable", run_schema_verification),
        ("3. CRUD verification (temp DB)", "callable", run_crud_verification),
        ("4. API integration verification (temp DB)", "callable", run_api_verification),
        ("5. AI database contract verification (temp DB)", "callable", run_ai_database_verification),
        ("6. Alembic consistency check", "subprocess", ["-m", "alembic", "check"]),
        ("7. Dependency compatibility (pip check)", "subprocess", ["-m", "pip", "check"]),
        ("8. Automated Pytest suite", "subprocess", ["-m", "pytest", "tests", "-q", "-rs"]),
    ]

    for label, kind, target in checks:
        if kind == "callable":
            ok = _run_callable(label, target)
        else:
            ok = _run_subprocess(label, target)  # type: ignore[arg-type]
        outcomes.append((label, "PASS" if ok else "FAIL"))

    faiss_available = is_faiss_available()
    outcomes.append(
        (
            "9. Optional real FAISS runtime integration",
            "PASS" if faiss_available else "SKIPPED (faiss-cpu/numpy not installed in Python 3.14.5)",
        )
    )

    print("\n================ CONSOLIDATED SUMMARY ================")
    passed_count = 0
    failed_count = 0
    skipped_count = 0
    for label, status in outcomes:
        print(f"  {status:7s} | {label}")
        if status == "PASS":
            passed_count += 1
        elif status == "FAIL":
            failed_count += 1
        else:
            skipped_count += 1

    print(
        f"\nTotals: passed={passed_count}, failed={failed_count}, skipped={skipped_count}"
    )
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(run_all())
