# StyleSense Standalone Mock API (Phases 4A, 4B & 4C — Development Only)

> **WARNING — DEVELOPMENT ONLY:** This standalone FastAPI mock server is strictly for **local frontend development and integration testing**. It uses volatile in-memory state, deterministic rule-based replies, fictional JSON fixtures, and a mock-only JWT signing key (`stylesense-mock-api`). Never deploy it publicly, never use real credentials, and never expect mock cookies or simulated AI/shopping results to match real production services.

---

## 1. Purpose & Development-Only Limitations

- Completely isolated from `backend/`, `ai-service/`, `stylesense.db`, Alembic migrations, and external integrations.
- **No persistence:** All registrations, edits, closet items, generated outfits, assistant messages, wishlist updates, and calendar events live in memory (`mock_state`) and reset to seeded fixtures whenever the server restarts (`mock_state.reset()`).
- **No real AI or external services:** Never connects to SQLite, GroqCloud, FAISS, RAG, Cloudinary, SMTP, or third-party retailers.
- **Simulated outputs:** Generated outfits (`is_mock: true`), assistant chat turns (`[SIMULATED ASSISTANT — Mock Development Response]`), and shopping recommendations (`is_mock: true`, `is_verified: false`) are deterministic mock outputs. Product URLs and images use fictional `example.com` / SVG placeholder URLs and **INR integer minor-unit** prices (`189900` = ₹1,899.00), not live availability or retail pricing.
- **No binary uploads or computer vision:** No real image upload, body-proportion analysis, or email reset delivery is implemented.

---

## 2. Fictional Demo Credentials & Seeded Fixtures

Loaded into memory on startup from `mock-api/fixtures/users.json` and `mock-api/fixtures/catalogs.json`:

| User ID | Email | Password | Seeded Data Summary |
| --- | --- | --- | --- |
| `demo-user-1` | `maya.demo@example.com` | `DemoPass!2026` | Style DNA, INR preferences (`150000`–`500000`), 3 active + 1 inactive closet items, 1 outfit (`#1`), 1 conversation (`#1`), wishlist (`[1, 5]`), 1 calendar event (`#1`) |
| `demo-user-2` | `arjun.demo@example.com` | `DemoPass!2026` | Style DNA, INR preferences (`200000`–`750000`), 2 active closet items, 1 outfit (`#2`), 1 conversation (`#2`), wishlist (`[10]`), 1 calendar event (`#2`) |

Shared read-only catalogs in `catalogs.json`:
- **8** fictional fashion aesthetics (`id: 1..8`)
- **8** fictional/sample brands (`id: 1..8`)
- **22** fictional products (`id: 1..22`) across `top`, `bottom`, `outerwear`, `dress`, `footwear`, and `accessory` in `INR` minor units.

Calling `POST /api/auth/register` creates a fresh in-memory user initialized with empty Style DNA, default INR preferences, and an empty wishlist. Calling `mock_state.reset()` (used between pytest tests or on process restart) restores exact fixture state.

---

## 3. Authentication & User Isolation

Inspection of `frontend/src/services/api.js`, `frontend/src/features/auth/authApi.js`, and `frontend/src/context/AuthContext.jsx` showed that the frontend uses Axios `withCredentials: true` (cookie transport) against `/api/auth/*` and reads errors from `data.message` / `data.error`.

- **Cookie-JWT transport:** `POST /api/auth/register` and `POST /api/auth/login` set an `HttpOnly`, `SameSite=Lax` cookie (`stylesense_mock_session`) containing an HS256 mock JWT (`12h` TTL). `POST /api/auth/logout` revokes the token `jti` in memory and clears the cookie.
- **CORS:** Restricted to `http://localhost:5173` and `http://127.0.0.1:5173` with `allow_credentials=True`.
- **Fail-closed ownership:** Every user-owned resource (`style-dna`, `preferences`, `closet`, `outfits`, `conversations`, `wishlist`, `calendar/events`) derives `user_id` strictly from the authenticated JWT, forbids `user_id`/`id` injection (`extra="forbid"` → `422`), and returns `404` when accessing another user's resource ID.

---

## 4. Complete Endpoint Reference (28 Unique Paths, 41 Operations, `/api` Prefix)

### Health & Phase 4A Authentication
| Method & Path | Auth | Description |
| --- | --- | --- |
| `GET /health` | Public | Returns `{"status": "ok", "mode": "mock", "mock": true, ...}` |
| `POST /api/auth/register` | Public | Register user (`201` / `409` duplicate email) and set session cookie |
| `POST /api/auth/login` | Public | Authenticate demo/registered user (`401` invalid) and set cookie |
| `POST /api/auth/logout` | Public/Cookie | Revoke `jti` and clear session cookie |
| `GET /api/auth/profile` | Auth | Return current authenticated user (`401` if unauthenticated) |
| `POST /api/auth/forgot-password` | Public | Simulate reset token issuance (no email sent) |
| `POST /api/auth/reset-password` | Public | Consume mock reset token (`400` invalid/expired) |

### Phase 4B Style DNA, Preferences, Digital Closet & Outfits
| Method & Path | Auth | Description |
| --- | --- | --- |
| `GET /api/aesthetics` | Public | Paginated fashion aesthetics (`limit`, `offset`) |
| `GET /api/style-dna` | Auth | Retrieve authenticated user's Style DNA |
| `PUT /api/style-dna` | Auth | Update `user_type`, `preferred_colors`, `style_description`, `aesthetic_ids` (`404` invalid ID) |
| `GET /api/brands` | Public | Searchable, paginated fictional brand catalog (`search`, `limit`, `offset`) |
| `GET /api/preferences` | Auth | Retrieve fabric, fit, comfort, INR budget, and selected brands |
| `PUT /api/preferences` | Auth | Update preferences (`422` negative budget or `budget_max < budget_min`) |
| `PUT /api/preferences/brands` | Auth | Replace selected `brand_ids` (`404` invalid brand ID) |
| `GET /api/closet` | Auth | List active closet items (`category`, `color`, `fabric`, `brand_id`, `size`, `tag`, `search`, `limit`, `offset`) |
| `POST /api/closet` | Auth | Create active closet item (`201`) |
| `GET /api/closet/{item_id}` | Auth | Get owned active closet item (`404` inactive/cross-user) |
| `PATCH /api/closet/{item_id}` | Auth | Update owned active closet item |
| `DELETE /api/closet/{item_id}` | Auth | Soft-delete item (`is_active: false`) |
| `GET /api/outfits` | Auth | List user's outfits (`saved_only`, `occasion`, `limit`, `offset`) |
| `POST /api/outfits/generate` | Auth | Deterministically assemble outfit (`201`, `is_mock: true`) or validate explicit `clothing_item_ids` (`409` duplicate, `400` inactive, `404` cross-user) |
| `GET /api/outfits/{outfit_id}` | Auth | Get owned outfit (`404` cross-user) |
| `PATCH /api/outfits/{outfit_id}` | Auth | Save/unsave, rename, update `occasion` or `clothing_item_ids` |
| `POST /api/outfits/{outfit_id}/feedback` | Auth | Submit rating (`1..5`) and optional `comments` |

### Phase 4C Assistant, Shopping, Wishlist & Outfit Calendar (Provisional Contracts)
*(Frontend files `assistantApi.js`, `shoppingApi.js`, and `calendarApi.js` are empty placeholders, so these routes follow `docs/api-contracts.md` under `/api`.)*

| Method & Path | Auth | Description |
| --- | --- | --- |
| `GET /api/conversations` | Auth | List owned conversations (`limit`, `offset`) |
| `POST /api/conversations` | Auth | Create conversation (`201`) |
| `GET /api/conversations/{conversation_id}` | Auth | Get owned conversation metadata + message list (`404` cross-user) |
| `DELETE /api/conversations/{conversation_id}` | Auth | Delete owned conversation (`404` cross-user) |
| `GET /api/conversations/{conversation_id}/messages` | Auth | Paginated chronological message history |
| `POST /api/conversations/{conversation_id}/messages` | Auth | Submit non-empty user message (`422` blank) → returns simulated context-aware reply (`201`, `is_mock: true`) |
| `GET /api/products` | Public | Filter catalog by `category`, `brand_id`, `search`, `min_price`, `max_price`, `currency`, `limit`, `offset` (`422` if `max_price < min_price`) |
| `GET /api/products/recommendations` | Auth | Deterministic personalized product ranking using user preferences & budget (`is_mock: true`) |
| `GET /api/products/{product_id}` | Public | Retrieve single fictional product (`404` missing) |
| `GET /api/wishlist` | Auth | List authenticated user's saved products (`limit`, `offset`) |
| `POST /api/wishlist/{product_id}` | Auth | Add product (`201`, `409` duplicate, `404` invalid product) |
| `DELETE /api/wishlist/{product_id}` | Auth | Remove product from user's wishlist (`404` if missing/not wishlisted) |
| `GET /api/calendar/events` | Auth | List owned calendar events (`start_date`, `end_date`, `occasion`, `limit`, `offset`; `422` reversed dates) |
| `POST /api/calendar/events` | Auth | Create calendar event linked to owned `outfit_id` (`201`; `422` invalid ISO date; `404` missing/cross-user outfit) |
| `GET /api/calendar/events/{event_id}` | Auth | Get owned calendar event (`404` cross-user) |
| `PATCH /api/calendar/events/{event_id}` | Auth | Update owned event or re-link owned `outfit_id` |
| `DELETE /api/calendar/events/{event_id}` | Auth | Delete owned event (`404` cross-user) |

---

## 5. Request & Response Examples (Windows PowerShell)

```powershell
# 1. Authenticate and keep session cookie
$login = Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/auth/login" `
  -Method Post -ContentType "application/json" `
  -Body '{"email":"maya.demo@example.com","password":"DemoPass!2026"}' `
  -SessionVariable session

# 2. Ask the simulated fashion assistant a question
$conv = Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/conversations" `
  -Method Post -ContentType "application/json" `
  -Body '{"title":"Workwear check"}' -WebSession $session

Invoke-RestMethod -Uri ("http://127.0.0.1:8001/api/conversations/" + $conv.id + "/messages") `
  -Method Post -ContentType "application/json" `
  -Body '{"content":"Which color combination suits office comfort?"}' `
  -WebSession $session
# Response includes:
# {
#   "conversation_id": 2,
#   "user_message": { "role": "user", ... },
#   "assistant_message": { "role": "assistant", "content": "[SIMULATED ASSISTANT — Mock Development Response] ...", "is_mock": true },
#   "is_mock": true,
#   "source": "mock-simulated-assistant"
# }

# 3. Get personalized fictional shopping recommendations & add #2 to wishlist
Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/products/recommendations?limit=3" -WebSession $session
Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/wishlist/2" -Method Post -WebSession $session

# 4. Schedule owned outfit #1 on the Outfit Calendar
Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/calendar/events" `
  -Method Post -ContentType "application/json" `
  -Body '{"outfit_id":1,"title":"Client Coffee","event_date":"2026-12-22","occasion":"work","notes":"Smart-casual"}' `
  -WebSession $session
```

---

## 6. Known Differences from the Intended Real Backend (`/api/v1`)

1. **Prefix & Port:** Real backend targets `http://127.0.0.1:8000/api/v1` with `Authorization: Bearer <token>`; mock API runs on `http://127.0.0.1:8001/api` with `HttpOnly` cookie JWTs so `frontend/` works without edits.
2. **Auth Routes:** Real backend currently exposes `GET /api/v1/users/me` (`HTTPBearer`) without full `/api/v1/auth/*` cookie routes yet; mock API exposes `/api/auth/{register,login,logout,profile,forgot-password,reset-password}`.
3. **Products Demo Flag:** Real `GET /api/v1/products` hides demo items unless `include_demo=true` in `APP_ENV=development`; mock `GET /api/products` always serves the 22 fictional catalog items with `"is_mock": true` and `"is_verified": false`.
4. **AI Assistant & Recommendations:** Real backend will use GroqCloud + RAG + FAISS + Cloudinary/SQLite persistence; mock API uses deterministic in-memory selection and template synthesis.

---

## 7. Startup, Frontend Integration, Testing & Switching Back

### Start Mock API (Windows PowerShell)
From the repository root using the existing backend virtual environment (no extra installs needed):

```powershell
Push-Location mock-api
..\backend\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
Pop-Location
```

- Health: `http://127.0.0.1:8001/health`
- Interactive Swagger docs: `http://127.0.0.1:8001/docs`

### Connect React Frontend
Create `frontend/.env.local` (gitignored):

```env
VITE_API_BASE_URL=http://127.0.0.1:8001/api
VITE_ENABLE_DEV_AUTH_MOCK=false
```

Start Vite from `frontend/` and **open `http://127.0.0.1:5173`** (matching `127.0.0.1` on port `8001` for `SameSite=Lax` cookies):

```powershell
npm run dev -- --host 127.0.0.1
```

### Run All Focused Mock API Tests
From the repository root:

```powershell
Push-Location mock-api
..\backend\.venv\Scripts\python.exe -m pytest tests -v
Pop-Location
```

### Switch Back to the Real Backend When Available
1. Stop the mock server (`Ctrl+C`).
2. Delete `frontend/.env.local` or set `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1` (once frontend Bearer/auth alignment with `/api/v1` is finalized).
3. Start the real backend (`uvicorn app.main:app --host 127.0.0.1 --port 8000` inside `backend/`) and restart Vite (`npm run dev`).
