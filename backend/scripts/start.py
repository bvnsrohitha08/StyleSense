"""Production-safe backend startup script for Docker and local ASGI launches.

Execution sequence:
1. Validate environment settings and ensure the SQLite database directory exists.
2. Execute Alembic migrations to head.
3. Run production-safe, idempotent reference-data seeding (aesthetics & brands).
4. Launch Uvicorn on 0.0.0.0:${PORT:-8000}.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import subprocess
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from scripts.seed_reference_data import run_reference_seed  # noqa: E402

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("stylesense.backend.startup")


def prepare_database() -> None:
    """Validate runtime config, create SQLite parent dir, run Alembic, and seed references."""
    settings.validate_production_config()
    if settings.database_path is not None:
        settings.database_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info("Database directory ready at %s", settings.database_path.parent)

    logger.info("Applying Alembic migrations to head...")
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(BACKEND_DIR),
        check=True,
    )

    logger.info("Running production-safe reference-data initialization...")
    seed_code, counts = run_reference_seed()
    if seed_code != 0:
        raise RuntimeError("Reference-data seeding exited with a failure status.")
    logger.info("Reference data initialized: %s", counts)


def main() -> int:
    try:
        prepare_database()
    except Exception as exc:
        logger.error("Backend startup initialization failed: %s", exc)
        return 1

    raw_port = os.getenv("PORT", "8000").strip()
    try:
        port = int(raw_port)
    except ValueError:
        logger.error("Invalid PORT value: %r", raw_port)
        return 1

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "0.0.0.0",
        "--port",
        str(port),
    ]
    logger.info("Starting Uvicorn on 0.0.0.0:%s", port)
    if os.name == "posix":
        os.execvp(sys.executable, cmd)
    return subprocess.call(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
