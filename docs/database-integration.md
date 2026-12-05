# StyleSense Database Integration Guide (Phase 3)

This guide explains how StyleSense developers integrate with the SQLite3 + SQLAlchemy 2.x models, repositories, services, and seed scripts.

## 1. Configuration & `app/config` Compatibility Mechanism

Configuration lives in `backend/app/config.py` (`Settings`, `get_settings`, `settings`, `BACKEND_DIR`, `resolve_sqlite_database_url`). Because an earlier Flask scaffold left an empty `backend/app/config/` package directory (`backend/app/config/__init__.py`), Python's import system resolves `import app.config` to `backend/app/config/__init__.py`.

To preserve existing placeholder files without breaking imports, `backend/app/config/__init__.py` acts as a compatibility bridge that loads and re-exports `backend/app/config.py` via `importlib.util.spec_from_file_location`. Always import settings via:

```python
from app.config import settings
```

## 2. Importing Repositories & Services

Import domain repositories and shared services directly from their modules:

```python
from app.modules.closet.repository import create_clothing_item, list_clothing_items
from app.modules.recommendations.repository import create_outfit
from app.services.database_service import transaction_scope
from app.services.user_context_service import get_user_context
```

## 3. Receiving a Session & Managing Transactions

In FastAPI routes, obtain a scoped `Session` via `get_db()` from `app/dependencies.py`. Repository functions never call `db.commit()` themselves; wrap writes in `transaction_scope(db)` (or commit explicitly in the service/route layer):

```python
from fastapi import Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.modules.closet.repository import create_clothing_item, list_clothing_items
from app.services.database_service import transaction_scope


def add_item_handler(user_id: int, db: Session = Depends(get_db)):
    with transaction_scope(db):
        item = create_clothing_item(
            db,
            user_id,
            name="Ivory Linen Shirt",
            category="top",
            color="ivory",
            fabric="linen",
        )
    return item


def get_wardrobe_handler(user_id: int, db: Session = Depends(get_db)):
    return list_clothing_items(db, user_id, limit=20, offset=0)
```

If an exception occurs inside `transaction_scope(db)`, the transaction is rolled back automatically and SQLAlchemy `IntegrityError` exceptions are translated into safe `DatabaseError` subclasses (`RecordNotFoundError`, `DuplicateRecordError`, `InvalidDataError`, `OwnershipViolationError`, `DatabaseConflictError`).

## 4. Retrieving Safe AI User Context

```python
from app.services.user_context_service import get_user_context

context = get_user_context(db, user_id)
```

`get_user_context(db, user_id)` aggregates Style DNA, aesthetics, brands, preferences, active wardrobe summary, saved outfits, and recent feedback into a JSON-serializable dictionary while excluding `password_hash`, private image URLs, and other users' records.

## 5. User Ownership & External Asset Rules

- Never accept a raw `user_id` from an untrusted request payload; pass the authenticated user's ID explicitly to repository functions.
- `outfit_items` enforces `ON DELETE RESTRICT` on `clothing_items`: use `deactivate_clothing_item(db, user_id, item_id)` for soft deletion.
- Deleting rows in SQLite does **not** delete Cloudinary images or FAISS index vectors; coordinate external cleanup separately in later phases.
- Keep SQLite RAG metadata (`knowledge_documents`, `knowledge_chunks`) separated from FAISS vector indexes; never set `status="indexed"` until external indexing succeeds.

## 6. Running Alembic Migrations & Seed Scripts

Run from `backend/`:

```powershell
# Check current revision & schema parity
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check

# Apply migrations
.\.venv\Scripts\python.exe -m alembic upgrade head

# Seed shared catalog only (12 aesthetics, 10 brands, 20 demo products)
.\.venv\Scripts\python.exe -m scripts.seed_database --catalog-only

# Seed catalog + inactive demonstration users and sample records
.\.venv\Scripts\python.exe -m scripts.seed_database --demo
```

## 7. Running Verification & Automated Tests

Run from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_database
.\.venv\Scripts\python.exe -m scripts.verify_schema
.\.venv\Scripts\python.exe -m scripts.verify_crud
.\.venv\Scripts\python.exe -m scripts.verify_api
.\.venv\Scripts\python.exe -m scripts.verify_ai_database
.\.venv\Scripts\python.exe -m pytest tests -q
```

For full repository signatures and return types, see [database-crud.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-crud.md).
For FastAPI app startup, health checks, Pydantic contracts, and endpoint integration examples, see [database-api-integration.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-api-integration.md).
For AI context, RAG metadata, FAISS contracts, and recommendation persistence, see [database-ai-integration.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-ai-integration.md).
