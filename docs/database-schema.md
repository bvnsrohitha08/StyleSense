# StyleSense Database Schema Reference (Phase 2)

StyleSense uses **SQLite3** with **SQLAlchemy 2.x** (`Mapped`, `mapped_column`, `DeclarativeBase`) and **Alembic** migrations.

## Global Conventions

- **Primary Keys:** Auto-increment integer primary keys (`id`) for entity tables; composite primary keys for junction tables.
- **Naming:** `snake_case` for all table and column names; Alembic naming conventions (`ix_`, `uq_`, `ck_`, `fk_`, `pk_`) configured on `Base.metadata`.
- **Timestamps:** Stored as UTC (`DateTime(timezone=True)`, Python `utc_now` default + `CURRENT_TIMESTAMP` server default). API responses serialize timestamps in **ISO-8601 UTC** format (`YYYY-MM-DDTHH:MM:SSZ`).
- **JSON Fields:** Callable defaults (`list` or `dict`) prevent shared mutable state.
- **Monetary Values:** Stored as integers in minor currency units (e.g., paise) alongside a 3-letter ISO currency code (`INR` default).
- **External Assets:** Raw image binaries and FAISS vectors are **never** stored in SQLite; only private image references and FAISS metadata (`index_namespace`, `vector_id`) are stored.

---

## Module 1: Authentication

### 1. `users` (`User`)
- **Columns:**
  - `id` (`Integer`, PK)
  - `name` (`String(100)`, NOT NULL)
  - `email` (`String(255, collation='NOCASE')`, NOT NULL, unique index `ix_users_email`)
  - `password_hash` (`String(255)`, NOT NULL)
  - `is_active` (`Boolean`, NOT NULL, default `True`)
  - `created_at` (`DateTime(timezone=True)`, NOT NULL)
  - `updated_at` (`DateTime(timezone=True)`, NOT NULL)
- **Constraints & Indexes:** Case-insensitive uniqueness enforced via ORM normalization (`strip().lower()`) and SQLite `COLLATE NOCASE` unique index `ix_users_email`.
- **Ownership & Deletion:** Root owner entity. Deleting a `User` cascades to all user-owned records in safe topological order without affecting other users or shared catalogs (`aesthetics`, `brands`, `products`, shared `knowledge_documents`).

---

## Module 2: Style DNA

### 2. `style_dna` (`StyleDNA`)
- **Columns:** `id` (PK), `user_id` (`Integer`, FK -> `users.id` `ON DELETE CASCADE`, UNIQUE, NOT NULL), `user_type` (`String(100)`, NULL), `preferred_colors` (`JSON`, NOT NULL, default `list`), `style_description` (`Text`, NULL), `created_at`, `updated_at`.
- **Constraints:** `uq_style_dna_user_id` enforces at most one Style DNA profile per user.

### 3. `aesthetics` (`Aesthetic`)
- **Columns:** `id` (PK), `name` (`String(100)`, UNIQUE, NOT NULL), `description` (`Text`, NULL), `image_url` (`Text`, NULL), `created_at`.
- **Ownership:** Shared catalog; survives user deletion.

### 4. `user_aesthetics` (`UserAesthetic`)
- **Columns:** `user_id` (PK, FK -> `users.id` `ON DELETE CASCADE`), `aesthetic_id` (PK, FK -> `aesthetics.id` `ON DELETE CASCADE`), `created_at`.
- **Constraints:** Composite PK `(user_id, aesthetic_id)` prevents duplicate associations.

### 5. `body_analyses` (`BodyAnalysis`)
- **Columns:** `id` (PK), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, indexed, NOT NULL), `image_url` (`Text`, NULL, private image reference only), `proportion_summary` (`JSON`, NULL), `analysis_description` (`Text`, NULL), `user_confirmed` (`Boolean`, NOT NULL, default `False`), `consent_at` (`DateTime(timezone=True)`, NULL), `created_at`, `updated_at`.
- **Check Constraints:** `ck_body_analyses_photo_requires_consent`: `image_url IS NULL OR consent_at IS NOT NULL`.
- **Ownership & Deletion:** Optional per user; users may correct or delete their own records.

---

## Module 3: Brands & Clothing Preferences

### 6. `brands` (`Brand`)
- **Columns:** `id` (PK), `name` (`String(150)`, UNIQUE, NOT NULL), `website` (`Text`, NULL), `logo_url` (`Text`, NULL), `created_at`.
- **Ownership & Deletion:** Shared catalog. Deleting a `Brand` cascades `user_brands` and sets `brand_id = NULL` (`ON DELETE SET NULL`) on `clothing_items` and `products`.

### 7. `user_brands` (`UserBrand`)
- **Columns:** `user_id` (PK, FK -> `users.id` `ON DELETE CASCADE`), `brand_id` (PK, FK -> `brands.id` `ON DELETE CASCADE`), `created_at`.

### 8. `preferences` (`Preference`)
- **Columns:** `id` (PK), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, UNIQUE, NOT NULL), `preferred_fabrics` (`JSON`, NOT NULL, default `list`), `preferred_fit` (`String(100)`, NULL), `comfort_preferences` (`JSON`, NOT NULL, default `dict`), `budget_min` (`Integer`, NULL), `budget_max` (`Integer`, NULL), `currency` (`String(3)`, NOT NULL, default `'INR'`), `created_at`, `updated_at`.
- **Check Constraints:**
  - `ck_preferences_budget_min_nonnegative`: `budget_min IS NULL OR budget_min >= 0`
  - `ck_preferences_budget_max_nonnegative`: `budget_max IS NULL OR budget_max >= 0`
  - `ck_preferences_budget_range_valid`: `budget_min IS NULL OR budget_max IS NULL OR budget_max >= budget_min`

---

## Module 4: Digital Closet

### 9. `clothing_items` (`ClothingItem`)
- **Columns:** `id` (PK), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, NOT NULL), `name` (`String(150)`, NOT NULL), `category` (`String(100)`, NOT NULL), `subcategory` (`String(100)`, NULL), `color` (`String(100)`, NULL), `fabric` (`String(100)`, NULL), `brand_id` (FK -> `brands.id` `ON DELETE SET NULL`, NULL), `size` (`String(50)`, NULL), `image_url` (`Text`, NULL), `ai_description` (`Text`, NULL), `tags` (`JSON`, NOT NULL, default `list`), `is_active` (`Boolean`, NOT NULL, default `True`), `created_at`, `updated_at`.
- **Constraints & Indexes:**
  - `uq_clothing_items_id_user_id` on `(id, user_id)` for ownership-safe composite FKs.
  - Indexes: `ix_clothing_items_user_id`, `ix_clothing_items_user_category_active`, `ix_clothing_items_user_color`, `ix_clothing_items_brand_id`.
- **Deletion Rule:** Prefer soft deletion (`is_active = False`) when referenced by saved outfits; `outfit_items` enforces `ON DELETE RESTRICT` against `clothing_items(id, user_id)`.

---

## Module 5: AI Outfit Recommendations

### 10. `outfits` (`Outfit`)
- **Columns:** `id` (PK), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, NOT NULL), `name` (`String(150)`, NOT NULL), `occasion` (`String(100)`, NULL), `ai_reasoning` (`Text`, NULL), `is_saved` (`Boolean`, NOT NULL, default `False`), `created_at`, `updated_at`.
- **Constraints & Indexes:** `uq_outfits_id_user_id` on `(id, user_id)`; indexes `ix_outfits_user_id`, `ix_outfits_user_occasion`.

### 11. `outfit_items` (`OutfitItem`)
- **Columns:** `outfit_id` (PK), `clothing_item_id` (PK), `user_id` (`Integer`, NOT NULL), `created_at`.
- **Constraints & Indexes:**
  - Composite PK `(outfit_id, clothing_item_id)` prevents duplicate clothing items in the same outfit.
  - `fk_outfit_items_outfit_ownership`: `(outfit_id, user_id)` -> `outfits(id, user_id)` `ON DELETE CASCADE`.
  - `fk_outfit_items_clothing_ownership`: `(clothing_item_id, user_id)` -> `clothing_items(id, user_id)` `ON DELETE RESTRICT`.
  - Indexes: `ix_outfit_items_user_id`, `ix_outfit_items_clothing_item_id`.

### 12. `outfit_feedback` (`OutfitFeedback`)
- **Columns:** `id` (PK), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, NOT NULL), `outfit_id` (`Integer`, NOT NULL), `rating` (`Integer`, NOT NULL), `comments` (`Text`, NULL), `created_at`, `updated_at`.
- **Constraints & Indexes:**
  - `fk_outfit_feedback_outfit_ownership`: `(outfit_id, user_id)` -> `outfits(id, user_id)` `ON DELETE CASCADE`.
  - `uq_outfit_feedback_user_id_outfit_id`: at most one feedback record per user per outfit.
  - `ck_outfit_feedback_rating_range`: `rating >= 1 AND rating <= 5`.
  - Index: `ix_outfit_feedback_outfit_id`.

---

## Module 6: AI Fashion Assistant

### 13. `conversations` (`Conversation`)
- **Columns:** `id` (PK), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, indexed, NOT NULL), `title` (`String(200)`, NULL), `created_at`, `updated_at`.

### 14. `messages` (`Message`)
- **Columns:** `id` (PK), `conversation_id` (FK -> `conversations.id` `ON DELETE CASCADE`, NOT NULL), `role` (`String(20)`, NOT NULL), `content` (`Text`, NOT NULL), `image_url` (`Text`, NULL), `created_at`.
- **Constraints & Indexes:** `ck_messages_role_valid` (`role IN ('user', 'assistant')`); index `ix_messages_conversation_created_at` on `(conversation_id, created_at)`.
- **Ownership:** Inherited from `conversations.user_id`; service queries must always verify conversation ownership.

---

## Module 7: Shopping Recommendations

### 15. `products` (`Product`)
- **Columns:** `id` (PK), `brand_id` (FK -> `brands.id` `ON DELETE SET NULL`, indexed, NULL), `name` (`String(200)`, NOT NULL), `category` (`String(100)`, indexed, NOT NULL), `description` (`Text`, NULL), `price` (`Integer`, NULL), `currency` (`String(3)`, NOT NULL, default `'INR'`), `product_url` (`Text`, UNIQUE, NOT NULL), `image_url` (`Text`, NULL), `source` (`String(100)`, NULL), `last_verified_at` (`DateTime(timezone=True)`, NULL), `is_active` (`Boolean`, NOT NULL, default `True`), `created_at`, `updated_at`.
- **Check Constraints:** `ck_products_price_nonnegative`: `price IS NULL OR price >= 0`.

### 16. `wishlist_items` (`WishlistItem`)
- **Columns:** `user_id` (PK, FK -> `users.id` `ON DELETE CASCADE`), `product_id` (PK, FK -> `products.id` `ON DELETE CASCADE`), `created_at`.

---

## Module 8: Outfit Calendar

### 17. `calendar_events` (`CalendarEvent`)
- **Columns:** `id` (PK), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, NOT NULL), `outfit_id` (`Integer`, NOT NULL), `title` (`String(150)`, NOT NULL), `event_date` (`Date`, NOT NULL), `occasion` (`String(100)`, NULL), `notes` (`Text`, NULL), `created_at`, `updated_at`.
- **Constraints & Indexes:**
  - `fk_calendar_events_outfit_ownership`: `(outfit_id, user_id)` -> `outfits(id, user_id)` `ON DELETE CASCADE`.
  - Indexes: `ix_calendar_events_user_event_date` on `(user_id, event_date)`, `ix_calendar_events_outfit_id`.

---

## Module 9: RAG Metadata

### 18. `knowledge_documents` (`KnowledgeDocument`)
- **Columns:** `id` (PK), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, indexed, NULL), `title` (`String(250)`, NOT NULL), `source` (`Text`, NULL), `source_type` (`String(50)`, NULL), `content_hash` (`String(64)`, indexed, NULL), `status` (`String(30)`, NOT NULL, default `'pending'`), `created_at`, `updated_at`.
- **Constraints:** `ck_knowledge_documents_status_valid`: `status IN ('pending', 'processing', 'indexed', 'failed')`.
- **Ownership:** `user_id IS NULL` for shared fashion knowledge; non-null `user_id` for private user knowledge.

### 19. `knowledge_chunks` (`KnowledgeChunk`)
- **Columns:** `id` (PK), `document_id` (FK -> `knowledge_documents.id` `ON DELETE CASCADE`, NOT NULL), `chunk_index` (`Integer`, NOT NULL), `vector_id` (`Integer`, NULL), `index_namespace` (`String(200)`, NOT NULL), `chunk_text` (`Text`, NOT NULL), `embedding_model` (`String(200)`, NULL), `created_at`.
- **Constraints & Indexes:**
  - `uq_knowledge_chunks_document_id_chunk_index` on `(document_id, chunk_index)`.
  - `uq_knowledge_chunks_index_namespace_vector_id` on `(index_namespace, vector_id)` (multiple `NULL` `vector_id` values allowed until FAISS indexing succeeds).
  - `ck_knowledge_chunks_chunk_index_nonnegative`: `chunk_index >= 0`.
  - `ck_knowledge_chunks_vector_id_nonnegative`: `vector_id IS NULL OR vector_id >= 0`.
  - Index: `ix_knowledge_chunks_document_id`.
