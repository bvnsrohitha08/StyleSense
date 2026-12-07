# StyleSense Database Testing & Verification Guide

All automated tests run against isolated temporary SQLite databases under Pytest's `tmp_path` and **never** modify `backend/data/database/stylesense.db`.

## 1. Consolidated Verification Command

Run from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_all
```

This orchestrates foundation checks, schema inspection, temporary-DB CRUD/API/AI contract verifiers, `alembic check`, `pip check`, and the full Pytest suite, while reporting real FAISS availability separately.

## 2. Individual Verification Scripts

| Script | Scope | Target DB |
| --- | --- | --- |
| `python -m scripts.verify_database` | Python, SQLite, SQLAlchemy, `SELECT 1`, FK, WAL, `busy_timeout`, `integrity_check` | Configured dev DB |
| `python -m scripts.verify_schema` | All 19 tables, PKs, FKs, unique/check constraints, `foreign_key_check`, Alembic head | Configured dev DB |
| `python -m scripts.verify_crud` | End-to-end repository CRUD, user context, cross-user rejection, rollback | Temporary DB |
| `python -m scripts.verify_api` | FastAPI startup, `/health`, `/health/database`, OpenAPI, catalog, fail-closed auth, test-override CRUD | Temporary DB |
| `python -m scripts.verify_ai_database` | AI context, wardrobe, RAG lifecycle/isolation, vector resolution (`InMemoryTestVectorIndex`), recommendations | Temporary DB |
| `python -m scripts.backup_database --verify-restore-temp` | Online WAL backup + integrity check + temp-DB restoration | Dev DB -> `backups/` + temp DB |

## 3. Automated Pytest Suites

Run from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v -rs
```

Test modules:
- `tests/test_database.py` — Engine, connection, `SELECT 1`, pragmas, `get_db()` lifecycle, path resolution, temp DB isolation
- `tests/test_models.py` — 19-table registration, case-insensitive emails, unique/check constraints, FK rejection, rollbacks
- `tests/test_relationships.py` — Cross-user composite FKs, `RESTRICT`/`SET NULL`/`CASCADE`, safe user account deletion
- `tests/test_migrations.py` — `alembic upgrade head`, `downgrade base` round-trip, zero autogenerate diff
- `tests/test_crud.py` — Auth/StyleDNA/Preferences/Closet/Feedback/Conversation CRUD and `transaction_scope`
- `tests/test_repositories.py` — Filtering, pagination, atomic outfit creation/rollback, cross-user isolation, RAG namespaces
- `tests/test_user_context.py` — User context completeness, empty profiles, secret & cross-user exclusion
- `tests/test_seed_database.py` — Catalog/demo counts, rerun idempotency, non-demo preservation, production refusal
- `tests/test_api_health.py` — FastAPI startup, `/health`, `/health/database` 200 & 503, OpenAPI/Swagger/ReDoc
- `tests/test_api_integration.py` — Public catalog, demo product exposure rules, authenticated closet CRUD, session cleanup
- `tests/test_api_security.py` — Fail-closed 401 protection, inactive user 403, cross-user 404 isolation
- `tests/test_ai_context.py` — AI user context, wardrobe retrieval, shopping separation
- `tests/test_rag_metadata.py` — Document lifecycle (`pending`/`processing`/`failed`), deduplication, shared restrictions
- `tests/test_vector_mapping.py` — Test-only `InMemoryTestVectorIndex` sync/failure/isolation + conditional real-FAISS test
- `tests/test_recommendation_persistence.py` — Hallucinated/inactive/duplicate/cross-user rejection, chat helpers, photo consent
- `tests/test_backup.py` — WAL backup creation, collision avoidance, integrity verification, isolated restoration

## 4. Skipped Tests & Known Deprecation Warnings

- **Skipped Test (`test_vector_mapping.py::test_real_faiss_temporary_index_integration`):** Skipped when `is_faiss_available()` is `False` because `faiss-cpu` and `numpy` are not installed in the Python `3.14.5` database environment.
- **Warning 1 (`OpenTelemetry`):** `fastapi/telemetry/_api.py` emits `DeprecationWarning: The opentelemetry._logs module is deprecated since version 1.46.0` (upstream FastAPI/OpenTelemetry compatibility; non-blocking, will resolve in newer FastAPI/OpenTelemetry releases).
- **Warning 2 (`Starlette TestClient`):** `fastapi/testclient.py` emits `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead` (upstream Starlette transition; non-blocking).
