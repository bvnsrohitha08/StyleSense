# StyleSense Postman Collection Guide

## 1. Start the Existing FastAPI Backend

From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## 2. Import Collection & Environment

1. Open Postman and click **Import**.
2. Import `postman/StyleSense.postman_collection.json`.
3. Import `postman/StyleSense.local.postman_environment.json`.
4. Select **StyleSense Local (FastAPI)** in the top-right environment selector.

## 3. Run Implemented Read-Only Smoke Tests

Run only the **Health** and **Public Catalogs** folders with Postman's Collection Runner (or send requests individually):
- `GET /health` -> expects `200 OK` (`status: "ok"`)
- `GET /health/database` -> expects `200 OK` (`database: "connected"`)
- `GET /api/v1/aesthetics`, `GET /api/v1/brands`, `GET /api/v1/products` -> expect `200 OK` with `items`, `limit`, `offset`, `count`.

## 4. Protected Endpoint Behavior

Protected routes (`User Profile`, `Style DNA`, `Preferences`, `Digital Closet`) currently use fail-closed authentication (`401 Unauthorized`) until the authentication teammate implements JWT issuance and verification in `app/dependencies.py::get_current_user`. Do not expect `200` on private routes without real JWT support.

## 5. Implemented vs. Proposed Requests

- Requests marked **`[PROPOSED - Not Implemented]`** document future contracts for all eight modules and return `404 Not Found` / `405 Method Not Allowed` until backend feature routers are added.
- Proposed and mutating requests are kept outside the `Health` and `Public Catalogs` smoke-test folders.

## 6. Updating Contracts After Backend Integration

After teammates merge auth or feature endpoints:
1. Verify live schemas at `http://127.0.0.1:8000/openapi.json`.
2. Update `docs/api-contracts.md` (promote implemented endpoints out of the PROPOSED section).
3. Update the corresponding Postman folder tests and descriptions.
