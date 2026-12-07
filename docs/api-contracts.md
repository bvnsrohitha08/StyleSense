# StyleSense API Contracts

> **Base URL (FastAPI):** `http://127.0.0.1:8000` · **API Prefix:** `/api/v1` · **OpenAPI:** `/openapi.json` · **Swagger UI:** `/docs`
>
> **Integration Status Note:** The backend now exposes `35` unique paths (`64` operations) including JWT Bearer `/api/v1/auth/*` (`register`, `login`, `logout`, `me`), Style DNA/body-analysis, Preferences/brands, Closet (including structured `POST /api/v1/closet/{item_id}/analyze` with `items[]` & `uncertainties[]`), Recommendations (`POST /api/v1/recommendations/generate` backed by `ai-service` `POST /recommendations/outfits` with explicit `rule_based_fallback`), Assistant (`POST /api/v1/assistant/chat` supporting `image_url` + provenance-rich `sources[]`), Shopping/products, and Calendar. Frontend (`frontend/src/features/*`) is wired to these real `/api/v1` contracts (with separate Mock mode on `:8001/api`).

---

## 1. Conventions

- **Pagination (`PaginatedResponse[T]`):** `limit` (`1..100`, default `20`), `offset` (`>= 0`, default `0`). Response envelope:
  ```json
  { "items": [], "limit": 20, "offset": 0, "count": 0 }
  ```
- **Error Format (`error_handlers.py`):**
  ```json
  { "detail": "Human-readable error message.", "error_code": "not_found" }
  ```
  Validation (`422`) adds `"errors": [{ "loc": [...], "msg": "...", "type": "..." }]`.
  Codes: `401` unauthenticated, `403` inactive user, `404` missing or cross-user resource (`not_found`), `409` duplicate/conflict (`duplicate_record`, `database_conflict`), `422` validation (`validation_error`, `invalid_data`), `500` server error, `503` DB unavailable.
- **Monetary Values:** Integer minor currency units (e.g., paise for `INR`).
- **Timestamps:** ISO-8601 UTC.
- **Authentication Status:** `app/dependencies.py::get_current_user` uses `HTTPBearer(auto_error=False)` and currently **fails closed with `401 Unauthorized`** until JWT issuance/verification is implemented by the auth teammate. `X-User-ID` and body `user_id` values are never trusted.

---

## 2. Implemented Endpoints (13 Verified)

Verified against `backend/app/api/health.py`, `backend/app/api/router.py`, and `backend/app/schemas/common.py`.

### Health (`backend/app/api/health.py`)

| Method & Path | Auth | Parameters / Body | Response (`200`) & Status Codes | Notes |
| --- | --- | --- | --- | --- |
| `GET /health` | Public | None | `200`: `{"status":"ok","service":"StyleSense API","version":"0.1.0"}` | Liveness check |
| `GET /health/database` | Public | None | `200`: `{"status":"ok","database":"connected"}` · `503`: `{"status":"unavailable","database":"unavailable"}` | Runs `SELECT 1`; omits paths/SQL |

### Public Catalog (`backend/app/api/router.py`, prefix `/api/v1`)

| Method & Path | Auth | Query Params | Response (`200`) & Status Codes | Validation & Rules |
| --- | --- | --- | --- | --- |
| `GET /api/v1/aesthetics` | Public | `limit` (1–100, def 20), `offset` (>=0, def 0) | `200`: `PaginatedResponse[AestheticResponse]` (`id, name, description, image_url`) · `422` | Read-only shared catalog |
| `GET /api/v1/brands` | Public | `search` (max 150), `limit`, `offset` | `200`: `PaginatedResponse[BrandResponse]` (`id, name, website, logo_url`) · `422` | Case-insensitive `search` |
| `GET /api/v1/products` | Public | `category`, `brand_id` (>=1), `search`, `min_price` (>=0), `max_price` (>=0), `currency` (3 chars), `include_demo` (bool, def `false`), `limit`, `offset` | `200`: `PaginatedResponse[ProductResponse]` (`id, brand_id, name, category, description, price, currency, product_url, image_url, source, last_verified_at, is_demonstration, is_verified`) · `422` | Price filter requires `currency`; demo items (`demo_catalog` / `example.com`) excluded unless `include_demo=true` and `APP_ENV=development` |

### Representative Authenticated Endpoints (Fail Closed `401` Until JWT Implemented)

All require `Authorization: Bearer <token>` (`get_current_active_user`). Inactive users receive `403`. Inaccessible or cross-user resources return `404`.

| Method & Path | Params / Request Body | Response & Status Codes | Ownership & Validation |
| --- | --- | --- | --- |
| `GET /api/v1/users/me` | None | `200`: `UserProfileResponse` (`id, name, email, is_active, created_at, updated_at`) · `401`, `403` | Excludes `password_hash` |
| `GET /api/v1/style-dna` | None | `200`: `StyleDNAResponse` (`id, user_type, preferred_colors, style_description, updated_at`) · `401`, `403`, `404` | Scoped to `current_user.id` |
| `GET /api/v1/preferences` | None | `200`: `PreferenceResponse` (`id, preferred_fabrics, preferred_fit, comfort_preferences, budget_min, budget_max, currency, updated_at`) · `401`, `403`, `404` | Scoped to `current_user.id` |
| `GET /api/v1/closet` | Query: `category`, `color`, `fabric`, `brand_id`, `search`, `limit`, `offset` | `200`: `PaginatedResponse[ClothingItemResponse]` · `401`, `403`, `422` | Active items owned by `current_user.id` |
| `POST /api/v1/closet` | `ClothingItemCreate` (`extra="forbid"`): `name`*, `category`*, `subcategory`, `color`, `fabric`, `brand_id`, `size`, `image_url`, `ai_description`, `tags` | `201`: `ClothingItemResponse` · `401`, `403`, `404` (bad `brand_id`), `422` | Rejects `user_id`/`id` in body |
| `GET /api/v1/closet/{item_id}` | Path: `item_id` (int) | `200`: `ClothingItemResponse` · `401`, `403`, `404` | Ownership enforced (`404` if other user) |
| `PATCH /api/v1/closet/{item_id}` | Path: `item_id`; Body: `ClothingItemUpdate` (`extra="forbid"`, partial fields) | `200`: `ClothingItemResponse` · `401`, `403`, `404`, `422` | Forbids `user_id`/`id` changes |
| `DELETE /api/v1/closet/{item_id}` | Path: `item_id` (int) | `200`: `ClothingItemResponse` (`is_active: false`) · `401`, `403`, `404` | Soft delete only (`is_active=false`) |

---

## 3. Frontend / Backend Compatibility Issues (Observed)

Inspected in `frontend/src/services/api.js` and `frontend/src/features/auth/authApi.js` (not modified):

1. **Base URL & Port Mismatch:** `api.js` defaults to `http://localhost:5000/api` (provisional Flask URL), while FastAPI runs on `http://127.0.0.1:8000` with `/api/v1`.
2. **Auth Path Mismatch:** `authApi.js` targets `/auth/profile`, `/auth/login`, `/auth/register`, `/auth/logout`, `/auth/forgot-password`, `/auth/reset-password`; FastAPI implements `GET /api/v1/users/me` and has no `/api/v1/auth/*` routes yet.
3. **Auth Transport Mismatch:** `api.js` uses `withCredentials: true` (cookie expectations) without an `Authorization: Bearer` header, whereas FastAPI `dependencies.py` expects `HTTPBearer`.
4. **Error Payload Mismatch:** `authApi.js` reads `data.message || data.error`, whereas FastAPI returns `{"detail", "error_code"}`.
5. **Registration Field Name:** `authApi.js` sends `fullName` / `full_name`, whereas SQLAlchemy `User` uses `name`.

---

## 4. PROPOSED Endpoints (Not Implemented — Requires Team Approval)

The following 33 contracts align with existing SQLAlchemy models and Phase 3–5 repositories, and **are not yet implemented**.

### 1. Authentication (6 Proposed)
- `POST /api/v1/auth/register` (Public) — Body: `{"name", "email", "password"}` -> `201` user + token/session *(requires auth alignment)*
- `POST /api/v1/auth/login` (Public) — Body: `{"email", "password"}` -> `200` access token + `UserProfileResponse`
- `POST /api/v1/auth/logout` (Auth) -> `200` `{"message"}`
- `POST /api/v1/auth/forgot-password` (Public) — Body: `{"email"}` -> `202` generic confirmation
- `POST /api/v1/auth/reset-password` (Public) — Body: `{"token", "password"}` -> `200` `{"message"}`
- `PATCH /api/v1/users/me` (Auth) — Body: `{"name"?, "email"?}` -> `200` `UserProfileResponse`

### 2. Style DNA & Body Analysis (6 Proposed)
- `PUT /api/v1/style-dna` (Auth) — Body: `{"user_type"?, "preferred_colors"?, "style_description"?}` -> `200` `StyleDNAResponse`
- `PUT /api/v1/style-dna/aesthetics` (Auth) — Body: `{"aesthetic_ids": [int]}` -> `200` `{"items": [AestheticResponse]}`
- `GET /api/v1/body-analyses` (Auth) — Query: `confirmed_only`, `limit`, `offset` -> `200` paginated records
- `POST /api/v1/body-analyses` (Auth) — Body: `{"image_url"?, "proportion_summary"?, "analysis_description"?, "user_confirmed", "consent_at"?}` -> `201` (`consent_at` required when `image_url` set)
- `PATCH /api/v1/body-analyses/{analysis_id}` (Auth) -> `200`
- `DELETE /api/v1/body-analyses/{analysis_id}` (Auth) -> `200` (triggers separate Cloudinary cleanup)

### 3. Brand & Comfort Preferences (2 Proposed)
- `PUT /api/v1/preferences` (Auth) — Body: `PreferenceUpdate` (`preferred_fabrics`, `preferred_fit`, `comfort_preferences`, `budget_min`, `budget_max`, `currency`) -> `200` `PreferenceResponse`
- `PUT /api/v1/preferences/brands` (Auth) — Body: `{"brand_ids": [int]}` -> `200` `{"items": [BrandResponse]}`

### 4. Digital Closet (1 Proposed)
- `POST /api/v1/closet/{item_id}/restore` (Auth) -> `200` `ClothingItemResponse` (`is_active: true`)

### 5. Outfit Recommendations (6 Proposed)
- `GET /api/v1/outfits` (Auth) — Query: `saved_only`, `occasion`, `limit`, `offset` -> `200` paginated outfits
- `POST /api/v1/outfits/generate` (Auth) — Body: `{"occasion"?, "notes"?}` -> `201` generated `Outfit` (persisted via `persist_ai_outfit_recommendation`)
- `GET /api/v1/outfits/{outfit_id}` (Auth) -> `200` outfit + items + feedback
- `PATCH /api/v1/outfits/{outfit_id}` (Auth) — Body: `{"name"?, "occasion"?, "is_saved"?, "clothing_item_ids"?}` -> `200`
- `DELETE /api/v1/outfits/{outfit_id}` (Auth) -> `200`
- `POST /api/v1/outfits/{outfit_id}/feedback` (Auth) — Body: `OutfitFeedbackCreate` (`rating: 1..5`, `comments?`) -> `200`

### 6. AI Personal Fashion Assistant (5 Proposed)
- `GET /api/v1/conversations` (Auth) — Query: `limit`, `offset` -> `200`
- `POST /api/v1/conversations` (Auth) — Body: `{"title"?}` -> `201`
- `GET /api/v1/conversations/{conversation_id}/messages` (Auth) — Query: `limit`, `offset` -> `200` chronological messages
- `POST /api/v1/conversations/{conversation_id}/messages` (Auth) — Body: `{"content", "image_url"?}` -> `201` user + assistant turn
- `DELETE /api/v1/conversations/{conversation_id}` (Auth) -> `200`

### 7. Shopping Recommendations & Wishlist (3 Proposed)
- `GET /api/v1/wishlist` (Auth) — Query: `limit`, `offset` -> `200` `PaginatedResponse[ProductResponse]`
- `POST /api/v1/wishlist/{product_id}` (Auth) -> `201` (`409` if duplicate)
- `DELETE /api/v1/wishlist/{product_id}` (Auth) -> `200`

### 8. Outfit Calendar (4 Proposed)
- `GET /api/v1/calendar/events` (Auth) — Query: `start_date`, `end_date`, `limit`, `offset` -> `200`
- `POST /api/v1/calendar/events` (Auth) — Body: `CalendarEventCreate` (`outfit_id`, `title`, `event_date`, `occasion?`, `notes?`) -> `201`
- `PATCH /api/v1/calendar/events/{event_id}` (Auth) -> `200`
- `DELETE /api/v1/calendar/events/{event_id}` (Auth) -> `200`
