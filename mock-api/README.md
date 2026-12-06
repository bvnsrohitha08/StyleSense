# StyleSense Standalone Mock API (Phase 4A — Development Only)

> **WARNING:** This mock server is strictly for **local frontend development and testing**. It uses in-memory storage and a mock-only JWT signing key (`stylesense-mock-api`). Never deploy it publicly, never use real credentials, and never expect mock cookies/tokens to work against the real backend.

## 1. Why This Exists & Provisional Contract Decisions

Inspection of `frontend/src/services/api.js`, `frontend/src/features/auth/authApi.js`, and `frontend/src/context/AuthContext.jsx` confirmed:
- `api.js` sets `withCredentials: true` (cookie transport, no `Authorization: Bearer` header).
- `authApi.js` calls `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/profile`, `/auth/forgot-password`, `/auth/reset-password` under `VITE_API_BASE_URL`.
- `authApi.js` expects `response.data.user` (`id`, `fullName`/`full_name`/`name`, `email`) and error messages in `data.message` / `data.error`.

This mock server implements those exact frontend contracts using **HttpOnly `SameSite=Lax` cookies** carrying development-only HS256 JWTs, while remaining completely independent of `backend/` and `stylesense.db`.

### Differences from Real Backend (`/api/v1`)
- Real backend runs on `http://127.0.0.1:8000` with prefix `/api/v1` and currently expects `HTTPBearer` (`GET /api/v1/users/me`).
- Mock server runs on `http://127.0.0.1:8001` with prefix `/api` (`POST /api/auth/login`, `GET /api/auth/profile`, etc.) so `frontend` works without modifying React source code.

## 2. Fictional Demo Credentials

Seeded in memory on startup from `mock-api/fixtures/users.json`:
- **Email:** `maya.demo@example.com` · **Password:** `DemoPass!2026`
- **Email:** `arjun.demo@example.com` · **Password:** `DemoPass!2026`

## 3. Starting the Mock API (Windows PowerShell)

From the repository root using the existing backend virtual environment (no extra installs needed):

```powershell
cd mock-api
..\backend\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
```

- Health check: `http://127.0.0.1:8001/health`
- Swagger UI: `http://127.0.0.1:8001/docs`

## 4. Connecting the React Frontend

Create `frontend/.env.local` (gitignored by `*.local` or `.env.*`):

```env
VITE_API_BASE_URL=http://127.0.0.1:8001/api
VITE_ENABLE_DEV_AUTH_MOCK=false
```

Start Vite from `frontend/` and **open the app using `127.0.0.1`** so the browser hostname matches `127.0.0.1:8001` for `SameSite=Lax` cookie delivery:

```powershell
npm run dev -- --host 127.0.0.1
```

Open: `http://127.0.0.1:5173`

## 5. Switching Back to the Real Backend

1. Stop the mock server (`Ctrl+C`).
2. Remove `frontend/.env.local` (or set `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1` once real backend auth routes are ready).
3. Restart Vite (`npm run dev`).

## 6. Running Focused Mock Tests

From `mock-api/`:

```powershell
..\backend\.venv\Scripts\python.exe -m pytest tests/test_auth.py -v
```
