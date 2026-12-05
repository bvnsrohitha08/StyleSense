# StyleSense FastAPI Database Integration Guide (Phase 4)

This guide documents how the StyleSense FastAPI application connects to the SQLite3 database foundation, repositories, Pydantic v2 schemas, error handlers, and authentication contracts.

## 1. Application Entry Point & Startup

- **FastAPI Entry Point:** `backend/app/main.py` (`create_app()`, module-level `app`)
- **API Base URL (local dev):** `http://127.0.0.1:8000` (versioned prefix `/api/v1`)
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **OpenAPI Schema:** `http://127.0.0.1:8000/openapi.json`

Start the development server from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Startup notes:
- Database tables are **not** auto-created on startup (`Alembic` remains authoritative).
- Demonstration data is **not** auto-seeded on startup.
- CORS is restricted via `CORS_ORIGINS` (defaults to `http://localhost:5173,http://127.0.0.1:5173`) and never uses wildcard `*` with credentials.
- All endpoints that use `get_db()` are synchronous `def` handlers so FastAPI runs them in the threadpool without blocking the async event loop.

## 2. Database Dependency & Transaction Ownership

Use `get_db()` (`app/dependencies.py`) and `transaction_scope(db)` (`app/services/database_service.py`):

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.auth.models import User
from app.modules.closet.repository import create_clothing_item, list_clothing_items
from app.schemas.common import ClothingItemCreate, ClothingItemResponse
from app.services.database_service import transaction_scope

router = APIRouter(prefix="/closet", tags=["Closet"])


@router.get("", response_model=list[ClothingItemResponse])
def list_items(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return list_clothing_items(db, current_user.id, limit=20, offset=0)


@router.post("", response_model=ClothingItemResponse, status_code=status.HTTP_201_CREATED)
def add_item(
    payload: ClothingItemCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    with transaction_scope(db):
        item = create_clothing_item(db, current_user.id, **payload.model_dump())
    db.refresh(item)
    return item
```

## 3. Pydantic v2 Request & Response Conventions

- Request schemas inherit from `StrictInputSchema` (`extra="forbid"`, `str_strip_whitespace=True`) in `app/schemas/common.py` so unexpected fields like `user_id` or `id` cannot be mass-assigned.
- Response schemas inherit from `ORMResponseSchema` (`from_attributes=True`) and omit `password_hash` and sensitive internal metadata.
- Monetary values (`price`, `budget_min`, `budget_max`) are integers in minor currency units (e.g., paise for `INR`).

## 4. Error Response Conventions

Registered globally in `backend/app/middleware/error_handlers.py`:

| Exception | HTTP Status | `error_code` |
| --- | --- | --- |
| `RecordNotFoundError` | `404` | `not_found` |
| `OwnershipViolationError` | `404` | `not_found` *(generic to avoid existence leaks)* |
| `DuplicateRecordError` | `409` | `duplicate_record` |
| `DatabaseConflictError` | `409` | `database_conflict` |
| `InvalidDataError` | `422` | `invalid_data` |
| `RequestValidationError` | `422` | `validation_error` |
| `DatabaseError` / `SQLAlchemyError` / `Exception` | `500` | `database_error` / `internal_error` |
| DB connectivity failure on `/health/database` | `503` | `{"status": "unavailable", "database": "unavailable"}` |

## 5. Pagination & Public vs. Private Endpoints

- Pagination query parameters: `limit` (`1..100`, default `20`), `offset` (`>= 0`, default `0`).
- **Public Catalog (`GET` only):** `GET /api/v1/aesthetics`, `GET /api/v1/brands`, `GET /api/v1/products`.
  - Fictional demo products (`source == "demo_catalog"` or `example.com` URLs) are **excluded by default** (`include_demo=false`) and are **never** returned when `APP_ENV != "development"`.
- **Private Endpoints:** Require `Depends(get_current_active_user)`. Pass `current_user.id` explicitly to every repository call.

## 6. Authentication Integration Contract

`app/dependencies.py` defines:
- `get_current_user(credentials, db) -> User`
- `get_current_active_user(current_user) -> User`

**Current Status (Blocker):** The authentication teammate has not yet implemented JWT issuance/verification in `backend/app/modules/auth/`. Accordingly, `get_current_user` **fails closed** with `401 Unauthorized` on real requests and never trusts `X-User-ID` or request-body `user_id` fields. Automated tests override `get_current_user` strictly via `app.dependency_overrides`.

## 7. Endpoint Inventory

### Implemented Endpoints
- `GET /health` — Minimal liveness check
- `GET /health/database` — `SELECT 1` readiness check (`200` or `503`)
- `GET /api/v1/aesthetics` — Public aesthetic catalog
- `GET /api/v1/brands` — Public brand catalog with `search`
- `GET /api/v1/products` — Public product catalog (demo items gated to dev `?include_demo=true`)
- `GET /api/v1/users/me` — Authenticated active user profile
- `GET /api/v1/style-dna` — Authenticated user's Style DNA
- `GET /api/v1/preferences` — Authenticated user's preferences
- `GET /api/v1/closet` — Authenticated user's active clothing items
- `POST /api/v1/closet` — Create owned clothing item
- `GET /api/v1/closet/{item_id}` — Get owned clothing item
- `PATCH /api/v1/closet/{item_id}` — Update owned clothing item
- `DELETE /api/v1/closet/{item_id}` — Soft-delete owned clothing item

### Proposed Feature Endpoints (For Feature Teammates)
- **Auth:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `PATCH /api/v1/users/me`
- **Style DNA:** `PUT /api/v1/style-dna`, `PUT /api/v1/style-dna/aesthetics`, `GET/POST/PATCH/DELETE /api/v1/body-analyses`
- **Preferences:** `PUT /api/v1/preferences`, `PUT /api/v1/preferences/brands`
- **Recommendations:** `GET/POST/PATCH/DELETE /api/v1/outfits`, `POST /api/v1/outfits/{id}/feedback`
- **Assistant:** `GET/POST/DELETE /api/v1/conversations`, `GET/POST /api/v1/conversations/{id}/messages`
- **Shopping:** `GET/POST/DELETE /api/v1/wishlist`
- **Calendar:** `GET/POST/PATCH/DELETE /api/v1/calendar/events`

## 8. Integration Examples for All 8 Feature Modules

1. **Auth:** `create_user(db, name=..., email=..., password_hash=...)`, `get_user_for_authentication(db, email)`
2. **Style DNA:** `upsert_style_dna(db, current_user.id, ...)`, `replace_user_aesthetics(db, current_user.id, aesthetic_ids)`
3. **Preferences:** `upsert_preferences(db, current_user.id, ...)`, `replace_user_brands(db, current_user.id, brand_ids)`
4. **Closet:** `create_clothing_item(db, current_user.id, ...)`, `deactivate_clothing_item(db, current_user.id, item_id)`
5. **Recommendations:** `create_outfit(db, current_user.id, ..., clothing_item_ids=...)`, `upsert_outfit_feedback(db, current_user.id, outfit_id, rating=...)`
6. **Assistant:** `create_conversation(db, current_user.id, ...)`, `add_message(db, current_user.id, conversation_id, role=..., content=...)`
7. **Shopping:** `list_products(db, ...)`, `add_to_wishlist(db, current_user.id, product_id)`
8. **Calendar:** `create_calendar_event(db, current_user.id, outfit_id=..., title=..., event_date=...)`, `list_monthly_events(db, current_user.id, year, month)`

## 9. Testing & Verification

From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_api
.\.venv\Scripts\python.exe -m pytest tests -q
```
