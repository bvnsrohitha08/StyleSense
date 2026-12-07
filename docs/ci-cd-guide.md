# StyleSense CI/CD Guide

This document explains how the `StyleSense CI` GitHub Actions workflow works, how to interpret results, and how to reproduce all checks locally.

## 1. Purpose of the CI Workflow

Defined in `.github/workflows/ci.yml`, `StyleSense CI` automatically validates backend database integrity, Alembic migration parity, FastAPI database integration, AI/RAG database contracts, frontend lint/build health, and standalone mock API regression tests on every pull request and push—without requiring production secrets, GroqCloud API keys, or local `.db` files.

## 2. Workflow Triggers

- **Pull requests** targeting `main`
- **Pushes** to `main`, `feature/devops-ci`, `feature/database`, `feature/frontend`, `feature/backend-migration`, `feature/mock-api`, and `feature/mock-api-ci`
- **Manual trigger** via `workflow_dispatch` in the GitHub Actions UI

`concurrency` cancels superseded in-progress runs for the same PR or branch ref, and top-level `permissions` are restricted to `contents: read`. `pull_request_target` is intentionally **not** used.

## 3. Selected Runtimes & Reasoning

- **Python `3.14` (`actions/setup-python@v5`):** Matches the verified local database runtime (`Python 3.14.5`) and all pinned versions in `backend/requirements.txt` (`sqlalchemy==2.1.10`, `fastapi==0.165.1`, `pydantic==2.14.4`, `alembic==1.20.1`).
- **Node.js `24` (`actions/setup-node@v4`):** Matches the local verified runtime (`v24.16.0`) and satisfies engine requirements for `vite@8.4.1` (`^20.19.0 || >=22.12.0`) and `eslint@10.16.0` (`^20.19.0 || ^22.13.0 || >=24`).

## 4. Backend Verification Job (`backend`)

Runs on `ubuntu-latest` (`working-directory: backend`, 15-minute timeout):
1. Checks out the repository and sets up Python `3.14` with pip caching keyed on `backend/requirements.txt`.
2. Installs dependencies from `backend/requirements.txt` and validates them with `python -m pip check`.
3. Initializes an **isolated CI SQLite database** (`DATABASE_URL=sqlite:///./data/database/stylesense_ci.db`, `APP_ENV=development`) inside the ephemeral GitHub runner using:
   - `python -m alembic upgrade head`
   - `python -m alembic current`
   - `python -m alembic heads`
4. Runs `python -m scripts.verify_all`, which orchestrates:
   - `scripts.verify_database` (connectivity, `SELECT 1`, foreign keys, WAL, `busy_timeout`, integrity)
   - `scripts.verify_schema` (19 tables, PKs, FKs, unique/check constraints, Alembic head)
   - `scripts.verify_crud` (isolated temp-DB CRUD & ownership)
   - `scripts.verify_api` (isolated temp-DB FastAPI startup, `/health`, `/health/database`, catalog, fail-closed `401`, test-override CRUD)
   - `scripts.verify_ai_database` (isolated temp-DB AI context, RAG lifecycle/isolation, recommendation persistence)
   - `alembic check` & `pip check`
   - `pytest tests -q -rs` (all database, model, migration, CRUD, API, AI-contract, and backup tests)
5. Runs `python -m scripts.backup_database --verify-restore-temp` against the isolated CI database.

### Optional AI & FAISS Handling
`faiss-cpu`, `numpy`, embedding models, GroqCloud, and Cloudinary are **not** installed or called in CI. `scripts.verify_all` reports real FAISS availability separately (`SKIPPED`), and `test_real_faiss_temporary_index_integration` is cleanly skipped via `@pytest.mark.skipif(not is_faiss_available())` while vector-resolution contracts are verified using the test-only `InMemoryTestVectorIndex`.

## 5. Frontend Verification Job (`frontend`)

Runs on `ubuntu-latest` (`working-directory: frontend`, 10-minute timeout):
1. Checks out the repository and sets up Node.js `24` with npm caching keyed on `frontend/package-lock.json`.
2. Installs exact lockfile dependencies with `npm ci`.
3. Runs `npm run lint` (ESLint) and `npm run build` (Vite production bundle).
4. Notes that a frontend automated test suite (`test` script in `frontend/package.json`) does not exist yet.

## 6. Inspecting Results & Troubleshooting

- **Viewing results:** Open the **Actions** tab on GitHub, select **StyleSense CI**, and inspect the separate `Backend & Database Verification` `Frontend Lint & Build`, and `Mock API Verification` jobs.
- **Inspecting failures:** Click the failed job and expand the failing step (`verify_all`, `alembic check`, `npm run lint`, or `npm run build`).
- **Common failures:**
  - `alembic check` fails: a model change was made without generating a migration (`python -m alembic revision --autogenerate -m "..."`).
  - `npm ci` fails: `package.json` was edited without updating `frontend/package-lock.json`.
  - `npm run lint` fails: ESLint rules (such as `no-unused-vars`) reported errors in `frontend/src/`.

## 7. Reproducing CI Checks Locally (Windows PowerShell)

From `backend/`:
```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic heads
.\.venv\Scripts\python.exe -m scripts.verify_all
.\.venv\Scripts\python.exe -m scripts.backup_database --verify-restore-temp
```

From `frontend/`:
```powershell
npm run lint
npm run build
```

## 8. Using the Pull Request Template

When opening a PR targeting `main`, GitHub pre-fills `.github/pull_request_template.md`. Complete all applicable checkboxes (API contract changes, migrations, testing performed, security/privacy, and the secret/hygiene checklist confirming no `.env`, `.db`, `.venv/`, `node_modules/`, private images, or private FAISS files are included).

## 9. CI vs. Deployment & Current Limitations

- **CI is not deployment:** Passing `StyleSense CI` does **not** deploy the app, merge branches, or verify production hosting.
- **Unverified external integrations:** Passing CI does **not** prove real JWT authentication, live GroqCloud responses, real FAISS vector indexing, Cloudinary uploads, or full frontend-to-backend E2E integration (recommended for future integration testing once teammate modules are merged).


## 10. Mock API Verification

The independent mock-api CI job verifies the standalone development mock server without starting the real backend, database, or AI service.

### Configuration

- Runner: ubuntu-latest
- Python: 3.14
- Working directory: mock-api
- Timeout: 10 minutes
- Dependencies: mock-api/requirements.txt
- Dependency verification: python -m pip check
- Tests: python -m pytest tests/ -v --tb=short

### Test Coverage

- JWT authentication and session handling.
- Registration, login, logout and authorization.
- Frontend CORS configuration.
- Style DNA, aesthetics, brands and preferences.
- Digital closet CRUD and user isolation.
- Simulated outfit recommendations and feedback.
- Simulated fashion assistant conversations.
- Shopping recommendations and wishlist operations.
- Outfit calendar management.

The initial baseline consists of 16 reported passing tests.

### Local Verification

From the repository root, run:

    cd mock-api
    ..\backend\.venv\Scripts\python.exe -m pytest tests/ -v

### Independence and Limitations

The mock API uses fictional fixtures and in-memory state.

No production secrets, SQLite database, GroqCloud, FAISS, Cloudinary, or external AI services are required.

Passing mock API tests does not establish production backend compatibility, real AI quality, or full frontend integration.

The mock API remains a development-only service.
