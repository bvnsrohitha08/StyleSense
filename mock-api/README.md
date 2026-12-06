# StyleSense Standalone Mock API (Phases 4A & 4B — Development Only)

> **WARNING:** This mock server is strictly for **local frontend development and testing**. It uses in-memory storage and a mock-only JWT signing key (`stylesense-mock-api`). Never deploy it publicly, never use real credentials, and never expect mock cookies/tokens to work against the real backend.

## 1. Why This Exists & Provisional Contract Decisions

Inspection of `frontend/src/services/api.js`, `frontend/src/features/auth/authApi.js`, and `frontend/src/context/AuthContext.jsx` confirmed:
- `api.js` sets `withCredentials: true` (cookie transport, no `Authorization: Bearer` header).
- `authApi.js` calls `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/profile`, `/auth/forgot-password`, `/auth/reset-password` under `VITE_API_BASE_URL`.
- `authApi.js` expects `response.data.user` (`id`, `fullName`/`full_name`/`name`, `email`) and error messages in `data.message` / `data.error`.
- The four Phase 4B frontend API client files (`frontend/src/features/styleDNA/styleDNAApi.js`, `preferences/preferencesApi.js`, `closet/closetApi.js`, and `recommendations/recommendationApi.js`) are currently empty placeholders, so the Phase 4B routes below are documented as **provisional `/api/*` contracts** aligned with the existing cookie-session setup.

This mock server implements auth and Phase 4B feature routes using **HttpOnly `SameSite=Lax` cookies** carrying development-only HS256 JWTs, while remaining completely independent of `backend/` and `stylesense.db`.

### Differences from Real Backend (`/api/v1`)
- Real backend runs on `http://127.0.0.1:8000` with prefix `/api/v1` and currently expects `HTTPBearer` (`GET /api/v1/users/me`).
- Mock server runs on `http://127.0.0.1:8001` with prefix `/api` (`POST /api/auth/login`, `GET /api/style-dna`, `GET /api/closet`, etc.) so `frontend` works without modifying React source code.
- Mock outfit generation (`POST /api/outfits/generate`) is deterministic and marks every outfit with `"is_mock": true` and `"source": "mock-deterministic-engine"` rather than calling GroqCloud, RAG, or FAISS.
- Closet images use placeholder SVG URLs (`image_url`) with no real image upload or body-proportion AI processing.

## 2. Fictional Fixtures & Demo Credentials

Seeded in memory on startup from `mock-api/fixtures/users.json` and `mock-api/fixtures/catalogs.json`:
- **Demo Users:**
  - `maya.demo@example.com` (`demo-user-1`) · Password: `DemoPass!2026`
  - `arjun.demo@example.com` (`demo-user-2`) · Password: `DemoPass!2026`
- **Catalog Fixtures (`catalogs.json`):**
  - 8 fictional fashion aesthetics (`id: 1..8`)
  - 8 fictional brands (`id: 1..8`)
  - Per-user `style_dna` and `preferences` (`budget_min`/`budget_max` in integer minor units, default currency `INR`)
  - Seeded closet items (`id: 1..4` for `demo-user-1` with item `4` inactive; `id: 5..6` for `demo-user-2`)
  - Pre-seeded outfits (`id: 1` for `demo-user-1`, `id: 2` for `demo-user-2`)

## 3. Endpoint Reference

### Phase 4A Authentication (`/api/auth/*`)
- `GET /health` — Server status (`mode: "mock"`, `mock: true`)
- `POST /api/auth/register` — Register new user and set session cookie
- `POST /api/auth/login` — Authenticate demo/registered user and set session cookie
- `POST /api/auth/logout` — Revoke mock session and clear cookie
- `GET /api/auth/profile` — Return current authenticated user
- `POST /api/auth/forgot-password` & `POST /api/auth/reset-password` — Simulated password reset flow

### Phase 4B Provisional Feature Endpoints (`/api/*`)
- **Style DNA**
  - `GET /api/aesthetics?limit=20&offset=0` — Public paginated aesthetics catalog
  - `GET /api/style-dna` — Retrieve authenticated user's style profile
  - `PUT /api/style-dna` — Update `user_type`, `preferred_colors`, `style_description`, and `aesthetic_ids` (`404` on unknown aesthetic IDs)
- **Brands & Preferences**
  - `GET /api/brands?search=&limit=20&offset=0` — Public searchable, paginated fictional brand catalog
  - `GET /api/preferences` — Retrieve fabric, fit, comfort, budget, and selected brands
  - `PUT /api/preferences` — Update preferences (`422` if `budget_min < 0` or `budget_max < budget_min`)
  - `PUT /api/preferences/brands` — Replace selected `brand_ids` (`404` on unknown brand IDs)
- **Digital Closet**
  - `GET /api/closet` — Filter by `category`, `color`, `fabric`, `brand_id`, `size`, `tag`, `search` + `limit`/`offset`
  - `POST /api/closet` (`201`) — Create active closet item owned by authenticated user (`extra="forbid"`, rejects `user_id` injection)
  - `GET /api/closet/{item_id}` — Retrieve owned active item (`404` for missing, inactive, or another user's item)
  - `PATCH /api/closet/{item_id}` — Update owned active item
  - `DELETE /api/closet/{item_id}` — Soft-delete (`is_active: false`)
- **Outfit Recommendations**
  - `GET /api/outfits?saved_only=false&occasion=&limit=20&offset=0` — List user's outfits
  - `POST /api/outfits/generate` (`201`) — Deterministically select active closet items for `occasion` or validate explicit `clothing_item_ids` (`409` duplicate, `400` inactive, `404` missing/cross-user)
  - `GET /api/outfits/{outfit_id}` — Retrieve owned outfit
  - `PATCH /api/outfits/{outfit_id}` — Save/unsave, rename, update `occasion` or `clothing_item_ids`
  - `POST /api/outfits/{outfit_id}/feedback` — Submit `rating` (`1..5`) and `comments`

### Example Requests (PowerShell)

```powershell
# 1. Login and preserve cookie session in $session
Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/auth/login" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"email":"maya.demo@example.com","password":"DemoPass!2026"}' `
  -SessionVariable session

# 2. Update Style DNA
Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/style-dna" `
  -Method Put `
  -ContentType "application/json" `
  -Body '{"user_type":"individual","preferred_colors":["ivory","sage"],"style_description":"Clean linen layers","aesthetic_ids":[1,4]}' `
  -WebSession $session

# 3. Generate a deterministic mock outfit
Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/outfits/generate" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"occasion":"office","max_items":3,"is_saved":true}' `
  -WebSession $session
```

## 4. Starting the Mock API (Windows PowerShell)

From the repository root using the existing backend virtual environment (no extra installs needed):

```powershell
Push-Location mock-api
..\backend\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
Pop-Location
```

- Health check: `http://127.0.0.1:8001/health`
- Swagger UI: `http://127.0.0.1:8001/docs`

## 5. Connecting the React Frontend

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

## 6. Switching Back to the Real Backend

1. Stop the mock server (`Ctrl+C`).
2. Remove `frontend/.env.local` (or set `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1` once real backend routes are ready).
3. Restart Vite (`npm run dev`).

## 7. Running Focused Mock Tests

From the repository root:

```powershell
Push-Location mock-api
..\backend\.venv\Scripts\python.exe -m pytest tests/test_auth.py tests/test_features.py -v
Pop-Location
```
