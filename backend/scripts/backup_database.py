"""Safe SQLite3 WAL-compatible backup and temporary-restoration utility."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import sys
import tempfile

from app.config import BACKEND_DIR, settings

DEFAULT_BACKUP_DIR = BACKEND_DIR / "backups"


def _unique_backup_path(output_dir: Path, stem: str = "stylesense_backup") -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    candidate = output_dir / f"{stem}_{stamp}.db"
    counter = 1
    while candidate.exists():
        candidate = output_dir / f"{stem}_{stamp}_{counter:02d}.db"
        counter += 1
    return candidate


def verify_sqlite_file_integrity(db_path: Path) -> tuple[bool, int]:
    """Run ``PRAGMA integrity_check`` and ``PRAGMA foreign_key_check`` on ``db_path``."""
    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        integrity = str(conn.execute("PRAGMA integrity_check").fetchone()[0]).lower()
        fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()
        table_count = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        return (integrity == "ok" and len(fk_violations) == 0), int(table_count)
    finally:
        conn.close()


def create_database_backup(
    source_path: Path | None = None,
    output_dir: Path | None = None,
) -> tuple[Path, int]:
    """Create a timestamped SQLite backup using SQLite's online backup API.

    Never copies WAL/SHM files blindly and never overwrites existing backups.
    Returns ``(backup_path, table_count)``.
    """
    src = source_path if source_path is not None else settings.database_path
    if src is None or not src.exists():
        raise FileNotFoundError(f"Configured SQLite database was not found: {src}")

    target_dir = output_dir if output_dir is not None else DEFAULT_BACKUP_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    backup_path = _unique_backup_path(target_dir)

    src_conn = sqlite3.connect(str(src), timeout=5.0)
    dst_conn = sqlite3.connect(str(backup_path))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    src_ok, src_tables = verify_sqlite_file_integrity(src)
    bak_ok, bak_tables = verify_sqlite_file_integrity(backup_path)
    if not src_ok or not bak_ok or src_tables != bak_tables:
        raise RuntimeError(
            f"Backup integrity verification failed (src_ok={src_ok}, bak_ok={bak_ok}, "
            f"src_tables={src_tables}, bak_tables={bak_tables})."
        )

    return backup_path, bak_tables


def restore_database_backup(backup_path: Path, target_path: Path) -> int:
    """Restore ``backup_path`` to ``target_path`` using SQLite's backup API.

    Refuses to overwrite an already-existing ``target_path`` to protect active data.
    Returns the verified restored table count.
    """
    if not backup_path.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_path}")
    if target_path.exists():
        raise FileExistsError(
            f"Target database already exists and will not be overwritten automatically: {target_path}"
        )

    bak_ok, _ = verify_sqlite_file_integrity(backup_path)
    if not bak_ok:
        raise RuntimeError("Source backup failed integrity check before restore.")

    target_path.parent.mkdir(parents=True, exist_ok=True)
    src_conn = sqlite3.connect(f"file:{backup_path.as_posix()}?mode=ro", uri=True)
    dst_conn = sqlite3.connect(str(target_path))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    restored_ok, restored_tables = verify_sqlite_file_integrity(target_path)
    if not restored_ok:
        raise RuntimeError("Restored database failed integrity verification.")
    return restored_tables


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Safely back up the StyleSense SQLite database.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_BACKUP_DIR,
        help="Destination directory for timestamped backups (defaults to backend/backups/).",
    )
    parser.add_argument(
        "--verify-restore-temp",
        action="store_true",
        help="Also verify restoring the created backup into an isolated temporary file.",
    )
    args = parser.parse_args(argv)

    try:
        backup_path, table_count = create_database_backup(output_dir=args.output_dir)
        size_bytes = backup_path.stat().st_size
        print(
            f"[PASS] Backup created: {backup_path} "
            f"(size={size_bytes} bytes, tables={table_count}, integrity=ok)"
        )

        if args.verify_restore_temp:
            with tempfile.TemporaryDirectory() as tmp_dir:
                temp_target = Path(tmp_dir) / "restored_verify.db"
                restored_tables = restore_database_backup(backup_path, temp_target)
                print(
                    f"[PASS] Temporary restoration verified: tables={restored_tables}, integrity=ok"
                )
    except Exception as exc:
        print(f"[FAIL] Database backup failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
