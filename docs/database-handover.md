# StyleSense Database Handover Document

## 1. Project & Branch Overview

- **Project:** StyleSense (Multimodal AI-Powered Fashion Recommendation Application)
- **Git Branch:** `feature/database`
- **Database Engine:** SQLite3 `3.50.4` (`backend/data/database/stylesense.db`, WAL mode, `PRAGMA foreign_keys = ON`, `busy_timeout = 5000 ms`)
- **Runtime & Libraries:** Python `3.14.5`, SQLAlchemy `2.1.10`, Alembic `1.20.1`, FastAPI `0.165.1`, Uvicorn `0.55.0`, Pydantic `2.14.4`, Pydantic Settings `2.16.4`, Pytest `9.2.0`, HTTPX `0.29.0`
- **Alembic Head Revision:** `92a5935b16e0` (`initial_schema_19_tables`)

## 2. Database Architecture & 19 Application Tables

All models inherit from `app.db.base.Base` (`SQLAlchemy 2.x DeclarativeBase`) with Alembic naming conventions and UTC timestamps (`DateTime(timezone=True)`):

1. `users` (`User`) — Account identity, `COLLATE NOCASE` unique email, `password_hash`, `is_active`
2. `style_dna` (`StyleDNA`) — 1:1 user style persona & `preferred_colors`
3. `aesthetics` (`Aesthetic`) — Shared fashion aesthetics catalog
4. `user_aesthetics` (`UserAesthetic`) — M:N user-to-aesthetic selections (`(user_id, aesthetic_id)` PK)
5. `body_analyses` (`BodyAnalysis`) — Optional proportion notes; check constraint requires `consent_at` for photo URLs
6. `brands` (`Brand`) — Shared fashion brand catalog
7. `user_brands` (`UserBrand`) — M:N user-to-brand selections (`(user_id, brand_id)` PK)
8. `preferences` (`Preference`) — 1:1 fabrics, fit, comfort JSON, nonnegative minor-unit budgets (`INR` default)
9. `clothing_items` (`ClothingItem`) — User wardrobe (`is_active` soft delete, `brand_id` `SET NULL`, `uq(id, user_id)`)
10. `outfits` (`Outfit`) — User-owned outfits (`uq(id, user_id)`)
11. `outfit_items` (`OutfitItem`) — Ownership-safe composite FKs to `outfits(id, user_id)` (`CASCADE`) and `clothing_items(id, user_id)` (`RESTRICT`)
12. `outfit_feedback` (`OutfitFeedback`) — 1–5 rating check, 1 feedback per `(user_id, outfit_id)`, ownership-safe composite FK
13. `conversations` (`Conversation`) — User-owned assistant threads
14. `messages` (`Message`) — Chronological `user`/`assistant` messages (`CASCADE` from `conversations`)
15. `products` (`Product`) — Shared product catalog (minor-unit nonnegative price, unique `product_url`, `brand_id` `SET NULL`)
16. `wishlist_items` (`WishlistItem`) — M:N user wishlist (`(user_id, product_id)` PK)
17. `calendar_events` (`CalendarEvent`) — Scheduled outfits with ownership-safe composite FK to `outfits(id, user_id)`
18. `knowledge_documents` (`KnowledgeDocument`) — Shared (`user_id IS NULL`) & private (`user_id` set) RAG metadata (`pending`/`processing`/`indexed`/`failed`)
19. `knowledge_chunks` (`KnowledgeChunk`) — Ordered chunk text, `embedding_model`, `index_namespace`, nullable `vector_id` (`uq(index_namespace, vector_id)`)

*(Plus Alembic's internal `alembic_version` table.)*

## 3. Configuration Compatibility Note

Both `backend/app/config.py` and `backend/app/config/__init__.py` exist because an earlier Flask scaffold left empty files in `backend/app/config/`. `backend/app/config/__init__.py` acts as a compatibility bridge that loads `backend/app/config.py` via `importlib.util.spec_from_file_location`, ensuring FastAPI, Alembic, scripts, and tests all share the exact same `Settings` / `settings` instance without deleting teammate placeholders.

## 4. Implementation Status Matrix

### Completed & Verified
- SQLite3 WAL/FK foundation (`app/config.py`, `app/database.py`, `app/dependencies.py`, `app/db/*`)
- All 19 SQLAlchemy 2.x models and Alembic initial migration (`92a5935b16e0`)
- All 9 domain repositories (`auth`, `style_dna`, `preferences`, `closet`, `recommendations`, `assistant`, `shopping`, `calendar`, `ai/rag`)
- `database_service.py` (`transaction_scope`) & `user_context_service.py` (`get_user_context`)
- FastAPI application (`app/main.py`), error handlers (`app/middleware/error_handlers.py`), Pydantic v2 schemas (`app/schemas/*`), health & public catalog endpoints, and fail-closed representative private endpoints (`app/api/*`)
- AI database contracts (`app/ai/rag/{contracts,metadata_service,retrieval_service}.py`, `app/ai/services/{context_builder,recommendation_persistence}.py`)
- Idempotent seed script (`scripts/seed_database.py`), WAL-safe backup script (`scripts/backup_database.py`), and verification scripts (`verify_database`, `verify_schema`, `verify_crud`, `verify_api`, `verify_ai_database`, `verify_all`)
- Complete documentation suite (`docs/database-*.md`)

### Implemented but Awaiting Teammate Integration
- **Authentication contract (`get_current_user` / `get_current_active_user`):** Currently fails closed with `401 Unauthorized` until the auth teammate implements JWT login/registration/verification in `app/modules/auth/`.
- **Vector index protocol (`VectorIndexProtocol`):** Database synchronization and SQLite resolution are verified against `InMemoryTestVectorIndex`; awaiting real `faiss-cpu` adapter in a Python 3.11/3.12 AI environment.
- **Representative private FastAPI endpoints:** Ready for live use once `get_current_user` verifies JWT tokens; remaining feature endpoints are ready to be wired by feature teammates using existing repositories.

### Not Implemented (Out of Database Scope)
- JWT token issuance/password hashing services
- GroqCloud LLM client, prompt execution, and chatbot streaming
- Real FAISS index generation and embedding model inference
- Cloudinary image upload middleware and external asset deletion workers
- Frontend UI integration (note: `frontend/src/services/api.js` currently targets port `5000/api` while FastAPI serves `/api/v1` on port `8000`)

### Optional Future Improvements
- Remove unused 0-byte Flask placeholder files (`run.py`, `wsgi.py`, `app/extensions.py`, `app/config/{database,settings,cloudinary}.py`, `instance/`, `app/modules/styleDNA/`) once approved by the team.
- Upgrade FastAPI/Starlette/OpenTelemetry when upstream resolves the two deprecation warnings.

## 5. Security & Performance Summary

- **Security:** Parameterized SQLAlchemy 2.x queries everywhere (no raw SQL string interpolation); `StrictInputSchema` (`extra="forbid"`) blocks mass assignment of `user_id`/`id`; cross-user lookups return generic `404`; `password_hash` and private `image_url` values are excluded from public/AI contexts; `body_analyses` enforces `consent_at` for photos; AI recommendations validate item existence, ownership, active status, and uniqueness before persistence.
- **Performance:** `EXPLAIN QUERY PLAN` verified indexed lookups (`ix_users_email`, `ix_clothing_items_user_id`, `ix_clothing_items_user_category_active`, `ix_outfits_user_id`, `ix_messages_conversation_created_at`, `ix_calendar_events_user_event_date`, `ix_products_category`, `ix_knowledge_documents_user_id`, and `knowledge_chunks` unique index) with pagination capped at `100` (`default=20`) and no long-running SQLite transactions held open during AI/embedding calls.

## 6. Deployment & Future PostgreSQL Migration Considerations

- **Persistent Storage:** In deployment, `backend/data/database/` must reside on a persistent volume so `stylesense.db` survives restarts.
- **Migrations & Backups:** Always run `python -m alembic upgrade head` before starting the app. Use `scripts.backup_database` (SQLite online backup API) and coordinate backups/cleanups with external FAISS indexes and Cloudinary storage.
- **Concurrency & Scaling:** SQLite (even with WAL mode and `busy_timeout=5000`) allows only one writer at a time and is designed for single-node/workshop scale, not multi-replica horizontal API deployments.
- **PostgreSQL Migration Path:** Switch `DATABASE_URL` to a PostgreSQL driver URL, run Alembic migrations against PostgreSQL, replace `users.email` `COLLATE NOCASE` with `citext` or a functional `lower(email)` unique index, and switch SQLite `connect_args` (`check_same_thread`) cleanly (already gated by `_is_sqlite_url` in `app/database.py`).

## 7. Quick Reference Documentation Map

- Setup: [database-setup.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-setup.md)
- Schema & ERD: [database-schema.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-schema.md), [database-erd.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-erd.md)
- CRUD & Integration: [database-crud.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-crud.md), [database-integration.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-integration.md)
- FastAPI & AI Integration: [database-api-integration.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-api-integration.md), [database-ai-integration.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-ai-integration.md)
- Testing: [database-testing.md](file:///c:/Users/joshu/Downloads/StyleSense/docs/database-testing.md)
