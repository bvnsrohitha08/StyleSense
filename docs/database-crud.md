# StyleSense Database CRUD & Repository Reference (Phase 3)

This document catalogs all implemented repository modules, transaction helpers, user context aggregation, and seeding commands for the StyleSense SQLite3 + SQLAlchemy 2.x access layer.

## Core Conventions

- **Session Injection:** Every repository function accepts `db: Session` as its first parameter and **never commits automatically** (it may call `db.flush()` to materialize primary keys or validate constraints).
- **Transaction Boundaries:** Callers (services or FastAPI endpoints) own commits via `transaction_scope(db)` or explicit `db.commit()` / `db.rollback()`.
- **Pagination:** Collection functions accept `limit: int = 20` (clamped to `MAX_PAGE_SIZE = 100`) and `offset: int = 0` via `normalize_pagination(limit, offset)`.
- **Ownership Rules:** Every private-data operation requires an explicit `user_id: int` derived from authenticated identity and filters by `(id, user_id)`. Missing or unauthorized records raise `RecordNotFoundError` or `OwnershipViolationError` without leaking whether another user's record exists.
- **Error Hierarchy (`app/db/exceptions.py`):**
  - `DatabaseError` (base)
  - `RecordNotFoundError`
  - `DuplicateRecordError`
  - `InvalidDataError`
  - `OwnershipViolationError`
  - `DatabaseConflictError`

---

## 1. Transaction & Exception Service (`backend/app/services/database_service.py`)

- `transaction_scope(db: Session) -> Iterator[Session]` — Context manager that commits on clean exit, rolls back on any error, and translates SQLAlchemy `IntegrityError` / `SQLAlchemyError` into safe `DatabaseError` subclasses.
- `run_in_transaction(db: Session, operation: Callable[[Session], T]) -> T` — Executes `operation(db)` inside `transaction_scope(db)`.
- `translate_integrity_error(exc: IntegrityError) -> DatabaseError` — Maps raw DB constraint errors to domain exceptions without leaking raw SQL.

---

## 2. Authentication Repository (`backend/app/modules/auth/repository.py`)

- `normalize_email(email: str) -> str`
- `create_user(db: Session, *, name: str, email: str, password_hash: str, is_active: bool = True) -> User` *(pre-hashed password only; never accepts plaintext)*
- `get_user_by_id(db: Session, user_id: int, *, active_only: bool = False) -> User | None`
- `require_user_by_id(db: Session, user_id: int, *, active_only: bool = False) -> User`
- `get_user_for_authentication(db: Session, email: str) -> User | None` *(internal auth lookup only; returns `User` with `password_hash`)*
- `email_exists(db: Session, email: str) -> bool`
- `update_user_profile(db: Session, user_id: int, *, name: str | None = None, email: str | None = None) -> User`
- `update_password_hash(db: Session, user_id: int, new_password_hash: str) -> User`
- `set_user_active_status(db: Session, user_id: int, is_active: bool) -> User`
- `to_safe_user_dict(user: User) -> dict[str, Any]` *(omits `password_hash`)*

---

## 3. Style DNA Repository (`backend/app/modules/style_dna/repository.py`)

- `get_style_dna(db: Session, user_id: int) -> StyleDNA | None`
- `upsert_style_dna(db: Session, user_id: int, *, user_type: str | None = None, preferred_colors: list[str] | None = None, style_description: str | None = None) -> StyleDNA`
- `update_preferred_colors(db: Session, user_id: int, preferred_colors: list[str]) -> StyleDNA`
- `update_user_type(db: Session, user_id: int, user_type: str | None) -> StyleDNA`
- `update_style_description(db: Session, user_id: int, style_description: str | None) -> StyleDNA`
- `list_aesthetics(db: Session, *, limit: int = 20, offset: int = 0) -> list[Aesthetic]`
- `list_user_aesthetics(db: Session, user_id: int) -> list[Aesthetic]`
- `add_user_aesthetic(db: Session, user_id: int, aesthetic_id: int) -> UserAesthetic`
- `remove_user_aesthetic(db: Session, user_id: int, aesthetic_id: int) -> bool`
- `replace_user_aesthetics(db: Session, user_id: int, aesthetic_ids: list[int]) -> list[Aesthetic]`
- `create_body_analysis(db: Session, user_id: int, *, image_url: str | None = None, proportion_summary: dict[str, Any] | None = None, analysis_description: str | None = None, user_confirmed: bool = False, consent_at: datetime | None = None) -> BodyAnalysis` *(requires `consent_at` when `image_url` is set)*
- `get_body_analysis(db: Session, user_id: int, analysis_id: int) -> BodyAnalysis | None`
- `list_body_analyses(db: Session, user_id: int, *, confirmed_only: bool = False, limit: int = 20, offset: int = 0) -> list[BodyAnalysis]`
- `update_body_analysis(db: Session, user_id: int, analysis_id: int, *, proportion_summary: dict[str, Any] | None = None, analysis_description: str | None = None, user_confirmed: bool | None = None) -> BodyAnalysis`
- `delete_body_analysis(db: Session, user_id: int, analysis_id: int) -> bool` *(coordinate external Cloudinary deletion separately)*

---

## 4. Preferences & Brands Repository (`backend/app/modules/preferences/repository.py`)

- `validate_budget_and_currency(*, budget_min: int | None, budget_max: int | None, currency: str = "INR") -> str`
- `list_brands(db: Session, *, limit: int = 20, offset: int = 0) -> list[Brand]`
- `search_brands(db: Session, query: str, *, limit: int = 20, offset: int = 0) -> list[Brand]`
- `list_user_brands(db: Session, user_id: int) -> list[Brand]`
- `add_user_brand(db: Session, user_id: int, brand_id: int) -> UserBrand`
- `remove_user_brand(db: Session, user_id: int, brand_id: int) -> bool`
- `replace_user_brands(db: Session, user_id: int, brand_ids: list[int]) -> list[Brand]`
- `get_preferences(db: Session, user_id: int) -> Preference | None`
- `upsert_preferences(db: Session, user_id: int, *, preferred_fabrics: list[str] | None = None, preferred_fit: str | None = None, comfort_preferences: dict[str, Any] | None = None, budget_min: int | None = None, budget_max: int | None = None, currency: str = "INR") -> Preference`
- `update_preferred_fabrics(db: Session, user_id: int, preferred_fabrics: list[str]) -> Preference`
- `update_preferred_fit(db: Session, user_id: int, preferred_fit: str | None) -> Preference`
- `update_comfort_preferences(db: Session, user_id: int, comfort_preferences: dict[str, Any]) -> Preference`
- `update_budget_range(db: Session, user_id: int, *, budget_min: int | None, budget_max: int | None, currency: str | None = None) -> Preference`

---

## 5. Digital Closet Repository (`backend/app/modules/closet/repository.py`)

- `create_clothing_item(db: Session, user_id: int, *, name: str, category: str, subcategory: str | None = None, color: str | None = None, fabric: str | None = None, brand_id: int | None = None, size: str | None = None, image_url: str | None = None, ai_description: str | None = None, tags: list[str] | None = None) -> ClothingItem`
- `get_clothing_item(db: Session, user_id: int, item_id: int, *, include_inactive: bool = False) -> ClothingItem | None`
- `require_clothing_item(db: Session, user_id: int, item_id: int, *, include_inactive: bool = False) -> ClothingItem`
- `list_clothing_items(db: Session, user_id: int, *, category: str | None = None, subcategory: str | None = None, color: str | None = None, fabric: str | None = None, brand_id: int | None = None, search_query: str | None = None, include_inactive: bool = False, limit: int = 20, offset: int = 0) -> list[ClothingItem]`
- `update_clothing_item(db: Session, user_id: int, item_id: int, /, **updates: Any) -> ClothingItem` *(rejects ownership fields such as `user_id`)*
- `update_clothing_tags(db: Session, user_id: int, item_id: int, tags: list[str]) -> ClothingItem`
- `update_clothing_media(db: Session, user_id: int, item_id: int, *, image_url: str | None = None, ai_description: str | None = None) -> ClothingItem`
- `deactivate_clothing_item(db: Session, user_id: int, item_id: int) -> ClothingItem` *(soft delete)*
- `restore_clothing_item(db: Session, user_id: int, item_id: int) -> ClothingItem`
- `count_active_clothing_items(db: Session, user_id: int) -> int`

---

## 6. Outfit Recommendations Repository (`backend/app/modules/recommendations/repository.py`)

- `create_outfit(db: Session, user_id: int, *, name: str, occasion: str | None = None, ai_reasoning: str | None = None, is_saved: bool = False, clothing_item_ids: list[int] | None = None) -> Outfit` *(atomically validates item ownership, active status, and uniqueness)*
- `get_outfit(db: Session, user_id: int, outfit_id: int) -> Outfit | None`
- `require_outfit(db: Session, user_id: int, outfit_id: int) -> Outfit`
- `list_outfits(db: Session, user_id: int, *, saved_only: bool = False, occasion: str | None = None, limit: int = 20, offset: int = 0) -> list[Outfit]`
- `add_clothing_item_to_outfit(db: Session, user_id: int, outfit_id: int, clothing_item_id: int) -> OutfitItem`
- `remove_clothing_item_from_outfit(db: Session, user_id: int, outfit_id: int, clothing_item_id: int) -> bool`
- `replace_outfit_items(db: Session, user_id: int, outfit_id: int, clothing_item_ids: list[int]) -> Outfit`
- `set_outfit_saved(db: Session, user_id: int, outfit_id: int, is_saved: bool) -> Outfit`
- `update_outfit(db: Session, user_id: int, outfit_id: int, *, name: str | None = None, occasion: str | None = None, ai_reasoning: str | None = None, is_saved: bool | None = None) -> Outfit`
- `delete_outfit(db: Session, user_id: int, outfit_id: int) -> bool`
- `upsert_outfit_feedback(db: Session, user_id: int, outfit_id: int, *, rating: int, comments: str | None = None) -> OutfitFeedback`
- `get_outfit_feedback(db: Session, user_id: int, outfit_id: int) -> OutfitFeedback | None`
- `list_recent_outfit_feedback(db: Session, user_id: int, *, limit: int = 10, offset: int = 0) -> list[OutfitFeedback]`

---

## 7. Fashion Assistant Repository (`backend/app/modules/assistant/repository.py`)

- `create_conversation(db: Session, user_id: int, *, title: str | None = None) -> Conversation`
- `get_conversation(db: Session, user_id: int, conversation_id: int) -> Conversation | None`
- `require_conversation(db: Session, user_id: int, conversation_id: int) -> Conversation`
- `list_conversations(db: Session, user_id: int, *, limit: int = 20, offset: int = 0) -> list[Conversation]`
- `update_conversation_title(db: Session, user_id: int, conversation_id: int, title: str | None) -> Conversation`
- `delete_conversation(db: Session, user_id: int, conversation_id: int) -> bool`
- `add_message(db: Session, user_id: int, conversation_id: int, *, role: str, content: str, image_url: str | None = None) -> Message` *(verifies parent conversation ownership)*
- `list_conversation_messages(db: Session, user_id: int, conversation_id: int, *, limit: int = 20, offset: int = 0) -> list[Message]` *(chronological ascending)*
- `get_recent_conversation_messages(db: Session, user_id: int, conversation_id: int, *, limit: int = 20) -> list[Message]` *(latest N messages returned oldest-to-newest)*
- `count_conversation_messages(db: Session, user_id: int, conversation_id: int) -> int`

---

## 8. Shopping Repository (`backend/app/modules/shopping/repository.py`)

- `get_product(db: Session, product_id: int, *, active_only: bool = True) -> Product | None`
- `list_products(db: Session, *, category: str | None = None, brand_id: int | None = None, search_query: str | None = None, min_price: int | None = None, max_price: int | None = None, currency: str | None = None, active_only: bool = True, exclude_demo: bool = False, limit: int = 20, offset: int = 0) -> list[Product]` *(requires explicit `currency` when filtering by price)*
- `upsert_product(db: Session, *, name: str, category: str, product_url: str, brand_id: int | None = None, description: str | None = None, price: int | None = None, currency: str = "INR", image_url: str | None = None, source: str | None = None, last_verified_at: datetime | None = None, is_active: bool = True, trusted_internal: bool = True) -> Product`
- `add_to_wishlist(db: Session, user_id: int, product_id: int) -> WishlistItem`
- `remove_from_wishlist(db: Session, user_id: int, product_id: int) -> bool`
- `list_wishlist(db: Session, user_id: int, *, limit: int = 20, offset: int = 0) -> list[Product]`

---

## 9. Outfit Calendar Repository (`backend/app/modules/calendar/repository.py`)

- `create_calendar_event(db: Session, user_id: int, *, outfit_id: int, title: str, event_date: date, occasion: str | None = None, notes: str | None = None) -> CalendarEvent`
- `get_calendar_event(db: Session, user_id: int, event_id: int) -> CalendarEvent | None`
- `require_calendar_event(db: Session, user_id: int, event_id: int) -> CalendarEvent`
- `list_calendar_events(db: Session, user_id: int, *, limit: int = 20, offset: int = 0) -> list[CalendarEvent]`
- `list_events_for_date(db: Session, user_id: int, event_date: date, *, limit: int = 20, offset: int = 0) -> list[CalendarEvent]`
- `list_events_in_range(db: Session, user_id: int, start_date: date, end_date: date, *, limit: int = 20, offset: int = 0) -> list[CalendarEvent]`
- `list_monthly_events(db: Session, user_id: int, year: int, month: int, *, limit: int = 100, offset: int = 0) -> list[CalendarEvent]`
- `update_calendar_event(db: Session, user_id: int, event_id: int, *, outfit_id: int | None = None, title: str | None = None, event_date: date | None = None, occasion: str | None = None, notes: str | None = None) -> CalendarEvent`
- `delete_calendar_event(db: Session, user_id: int, event_id: int) -> bool`

---

## 10. RAG Metadata Repository (`backend/app/ai/rag/repository.py`)

- `user_namespace(user_id: int) -> str`
- `validate_namespace_ownership(document: KnowledgeDocument, index_namespace: str) -> None`
- `create_knowledge_document(db: Session, *, title: str, user_id: int | None = None, source: str | None = None, source_type: str | None = None, content_hash: str | None = None, status: str = "pending", trusted_internal: bool = False) -> KnowledgeDocument`
- `get_authorized_document(db: Session, document_id: int, *, user_id: int | None = None) -> KnowledgeDocument | None`
- `list_shared_documents(db: Session, *, status: str | None = None, limit: int = 20, offset: int = 0) -> list[KnowledgeDocument]`
- `list_user_documents(db: Session, user_id: int, *, status: str | None = None, limit: int = 20, offset: int = 0) -> list[KnowledgeDocument]`
- `update_document_status(db: Session, document_id: int, status: str, *, user_id: int | None = None, trusted_internal: bool = False, external_indexing_succeeded: bool = False) -> KnowledgeDocument`
- `create_document_chunks(db: Session, document_id: int, chunks: list[dict[str, Any]], *, user_id: int | None = None, trusted_internal: bool = False) -> list[KnowledgeChunk]`
- `list_document_chunks(db: Session, document_id: int, *, user_id: int | None = None, limit: int = 100, offset: int = 0) -> list[KnowledgeChunk]`
- `associate_chunk_vector_id(db: Session, chunk_id: int, vector_id: int, *, user_id: int | None = None, trusted_internal: bool = False) -> KnowledgeChunk`
- `get_authorized_chunk_by_vector(db: Session, *, index_namespace: str, vector_id: int, user_id: int | None = None) -> KnowledgeChunk | None`
- `delete_knowledge_document(db: Session, document_id: int, *, user_id: int | None = None, trusted_internal: bool = False) -> bool`

---

## 11. User Context Service (`backend/app/services/user_context_service.py`)

```python
get_user_context(
    db: Session,
    user_id: int,
    *,
    wardrobe_limit: int = 30,
    outfit_limit: int = 10,
    feedback_limit: int = 10,
    include_confirmed_body_preferences: bool = False,
    authorized_for_body_analysis: bool = False,
) -> dict[str, Any]
```

Returned dictionary keys:
- `user`: `{"id", "name", "is_active"}` *(no `password_hash`)*
- `style_dna`: `{"user_type", "preferred_colors", "style_description"}` or `None`
- `selected_aesthetics`: `[{"id", "name"}]`
- `preferred_colors`: `list[str]`
- `preferred_brands`: `[{"id", "name"}]`
- `preferences`: `{"preferred_fabrics", "preferred_fit", "comfort_preferences", "budget_min", "budget_max", "currency"}`
- `wardrobe_summary`: `{"active_item_count", "categories", "items"}` *(excludes private `image_url`)*
- `saved_outfits`: `[{"id", "name", "occasion", "ai_reasoning", "item_ids"}]`
- `recent_feedback`: `[{"outfit_id", "rating", "comments", "created_at"}]`
- `body_proportion_preferences` *(optional, included only when both `include_confirmed_body_preferences=True` and `authorized_for_body_analysis=True`, omitting private photos)*

---

## 12. Seed Data Commands (`backend/scripts/seed_database.py`)

Run from `backend/`:

```powershell
# Seed shared aesthetics (12), brands (10), and fictional catalog products (20)
.\.venv\Scripts\python.exe -m scripts.seed_database --catalog-only

# Seed catalog + fictional inactive demo users and sample module data
.\.venv\Scripts\python.exe -m scripts.seed_database --demo
```

Safety guarantees:
- Refuses to execute when `APP_ENV=production`.
- Idempotent across repeated runs; skips existing records and preserves non-demo users.
- Rolls back cleanly on any failure.
