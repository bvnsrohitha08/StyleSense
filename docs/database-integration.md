# StyleSense Database Integration Guide (Phase 2)

This guide explains how StyleSense developers interact with the SQLite3 + SQLAlchemy 2.x models and Alembic migrations.

## 1. Technology Stack & Files

- **Database:** SQLite3 (`backend/data/database/stylesense.db`)
- **ORM:** SQLAlchemy 2.x (`backend/app/database.py`, `backend/app/db/base.py`)
- **Migrations:** Alembic (`backend/alembic.ini`, `backend/migrations/`)
- **Session Dependency:** `get_db()` in `backend/app/dependencies.py`
- **Model Registry:** `backend/app/db/model_registry.py` (imports all 19 ORM models)

## 2. Importing Models

Import models directly from their domain module (or import `app.db.model_registry` when you need all mappers registered at startup):

```python
from app.modules.auth.models import User
from app.modules.closet.models import ClothingItem
from app.modules.recommendations.models import Outfit, OutfitItem, OutfitFeedback
from app.modules.style_dna.models import StyleDNA, Aesthetic, UserAesthetic, BodyAnalysis
from app.modules.preferences.models import Brand, UserBrand, Preference
from app.modules.assistant.models import Conversation, Message
from app.modules.shopping.models import Product, WishlistItem
from app.modules.calendar.models import CalendarEvent
from app.ai.rag.models import KnowledgeDocument, KnowledgeChunk
```

All models inherit from `app.db.base.Base` and use UTC timestamps (`DateTime(timezone=True)`), serialized as ISO-8601 UTC strings in API responses.

## 3. Accessing Database Sessions & Transaction Responsibilities

Always use `get_db()` in FastAPI routes instead of instantiating engines or sessions manually:

```python
from fastapi import Depends
from sqlalchemy.orm import Session
from app.dependencies import get_db

def list_items(db: Session = Depends(get_db)):
    ...
```

- `get_db()` creates a fresh `SessionLocal()` per request, rolls back on unhandled exceptions, and always closes the session.
- **Explicit commits:** `get_db()` never auto-commits. Services/routes must call `db.commit()` after write operations (or `db.flush()` when an ID is needed mid-transaction).
- **Never share a global session** across requests or background tasks.

## 4. User Ownership & Deletion Rules

- **Cross-user protection:** `outfit_items`, `outfit_feedback`, and `calendar_events` enforce composite foreign keys `(outfit_id, user_id) -> outfits(id, user_id)` and `(clothing_item_id, user_id) -> clothing_items(id, user_id)` at the SQLite level.
- **Conversation messages:** `messages` inherit ownership from `conversations.user_id`. Service-layer queries must always filter by `Conversation.user_id == current_user.id`.
- **Soft delete clothing items:** `outfit_items` enforces `ON DELETE RESTRICT` on `clothing_items`. Set `ClothingItem.is_active = False` instead of hard-deleting items used in saved outfits.
- **External assets cleanup:** Deleting SQLite rows (`BodyAnalysis`, `ClothingItem`, `KnowledgeChunk`) does **not** automatically remove Cloudinary images or FAISS index vectors. Later phases must run explicit external cleanup jobs.

## 5. SQLite vs. FAISS Separation

- SQLite stores only document metadata (`knowledge_documents`) and chunk-to-vector mappings (`knowledge_chunks.index_namespace`, `knowledge_chunks.vector_id`).
- Raw FAISS vector arrays are stored separately on disk, never as SQLite BLOBs.
- Phase 5 RAG queries must verify that `KnowledgeDocument.user_id IS NULL` matches shared namespaces (`shared`) and non-null `user_id` matches user-isolated namespaces (`user_{user_id}`).

## 6. Running & Creating Alembic Migrations

Run all commands from `backend/`:

```powershell
# Check current database revision and head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic heads

# Apply pending migrations
.\.venv\Scripts\python.exe -m alembic upgrade head

# Verify models match the migrated database
.\.venv\Scripts\python.exe -m alembic check

# Create a future migration after editing a model
.\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "describe_change"
```

Always review generated migration scripts in `backend/migrations/versions/` before running `upgrade head`. Never call `Base.metadata.create_all()` in application startup.

## 7. Inspecting & Verifying the SQLite Database

```powershell
# Foundation check (Python, SQLite, pragmas, integrity)
.\.venv\Scripts\python.exe -m scripts.verify_database

# Full 19-table schema, constraint, and Alembic revision check
.\.venv\Scripts\python.exe -m scripts.verify_schema

# Run full database test suite (uses isolated temporary DBs)
.\.venv\Scripts\python.exe -m pytest tests/test_database.py tests/test_models.py tests/test_relationships.py tests/test_migrations.py -v
```

## 8. Limitations & Future PostgreSQL Migration Notes

- SQLite enforces `COLLATE NOCASE` on `users.email`; when migrating to PostgreSQL in production, replace or pair this with `citext` or a functional unique index on `lower(email)`.
- SQLite allows multiple `NULL` values in `UNIQUE (index_namespace, vector_id)`; PostgreSQL (`NULLS DISTINCT` default) behaves identically.
- Monetary values (`budget_min`, `budget_max`, `price`) are stored as integer minor units (`INR` paise), which maps directly to PostgreSQL `INTEGER`/`BIGINT`.
