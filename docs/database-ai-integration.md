# StyleSense AI, RAG & FAISS Database Integration Guide (Phase 5)

This guide documents the database-side integration contracts for StyleSense's AI outfit recommendation, personal fashion assistant, multimodal clothing analysis, shopping recommendation, and RAG pipelines.

## 1. SQLite vs. FAISS Responsibilities

| Responsibility | Authoritative Store | Notes |
| --- | --- | --- |
| User identity, ownership & permissions | **SQLite** (`users`, composite FKs) | FAISS never authorizes access. |
| Style DNA, preferences, wardrobe, outfits, feedback, chat | **SQLite** | Accessed via Phase 3 repositories & Phase 5 AI services. |
| Document metadata, chunk text, vector IDs & indexing status | **SQLite** (`knowledge_documents`, `knowledge_chunks`) | Never stores raw embedding float arrays. |
| Dense vector similarity search | **FAISS** (via `VectorIndexProtocol`) | Physically separated namespaces (`shared`, `user_{id}`). |
| Raw clothing / body images | **Cloudinary** | SQLite stores only image URL references + consent timestamps. |

## 2. Real FAISS Compatibility Status & Blocker

- **Current Database Runtime:** Python `3.14.5` (`backend/.venv`)
- **Installed AI Libraries:** `faiss-cpu` and `numpy` are **not installed** in `backend/.venv` (`is_faiss_available()` returns `False`).
- **Compatibility Blocker:** `faiss-cpu` prebuilt Windows wheels target Python `3.10`–`3.12` (and `3.13` depending on release); Python `3.14.5` compatibility is not established in this environment.
- **Database App Resilience:** All SQLite models, repositories, FastAPI endpoints, and synchronization contracts operate independently of FAISS (`VectorIndexProtocol` in `backend/app/ai/rag/contracts.py`).
- **Recommendation for AI Teammates:** Run the `ai-service` / embedding + FAISS index builder in a dedicated **Python 3.11 or 3.12** environment implementing `VectorIndexProtocol`, while keeping `backend/.venv` untouched. Automated tests in `tests/test_vector_mapping.py` and `scripts/verify_ai_database.py` use the explicitly labeled test-only `InMemoryTestVectorIndex` adapter.

## 3. Vector Index Contract & Parameters

Defined in `backend/app/ai/rag/contracts.py`:
- **Protocol:** `VectorIndexProtocol` (`is_available`, `add_vectors`, `search`, `remove_vectors`, `persist`, `reload`)
- **Default Embedding Dimension:** `EMBEDDING_DIMENSION_DEFAULT = 384` (configurable per index / embedding model; stored per chunk in `KnowledgeChunk.embedding_model`)
- **Similarity Metric:** `DEFAULT_SIMILARITY_METRIC = "cosine"` (normalized inner product; higher score in `[-1.0, 1.0]` means closer semantic match)
- **Namespaces:**
  - `shared` (or `shared:*`) — shared fashion knowledge (`KnowledgeDocument.user_id IS NULL`)
  - `user_{user_id}` (or `user_{user_id}:*`) — private user knowledge (`KnowledgeDocument.user_id == user_id`)

## 4. AI User Context Builder (`backend/app/ai/services/context_builder.py`)

```python
build_ai_user_context(
    db: Session,
    user_id: int,
    *,
    occasion: str | None = None,
    wardrobe_limit: int = 30,
    outfit_limit: int = 10,
    feedback_limit: int = 10,
    calendar_days_ahead: int = 14,
    include_calendar: bool = False,
    include_confirmed_body_preferences: bool = False,
    authorized_for_body_analysis: bool = False,
) -> dict[str, Any]
```

- Reuses `app.services.user_context_service.get_user_context` and `get_feedback_for_ai`.
- Returns a bounded, JSON-serializable dict containing `user` (`id`, `name`, `is_active`), `style_dna`, `selected_aesthetics`, `preferred_colors`, `preferred_brands`, `preferences`, `wardrobe_summary`, `saved_outfits`, `recent_feedback`, optional `request_context`, and optional `upcoming_calendar`.
- **Excluded:** `password_hash`, emails, tokens, API keys, private `image_url` references, unconfirmed body analyses, and other users' records.

## 5. Wardrobe, Feedback & Shopping Retrieval (`context_builder.py`)

- **Wardrobe Retrieval:**
  ```python
  get_wardrobe_for_ai(
      db: Session,
      user_id: int,
      *,
      category: str | None = None,
      subcategory: str | None = None,
      color: str | None = None,
      fabric: str | None = None,
      brand_id: int | None = None,
      tags: list[str] | None = None,
      occasion: str | None = None,
      include_inactive: bool = False,
      limit: int = 50,
      offset: int = 0,
  ) -> list[dict[str, Any]]
  ```
  Returns stable `id` values for active owned items only. AI outfit generators must reference only returned `id` values.

- **Feedback Retrieval:** `get_feedback_for_ai(db, user_id, *, occasion=None, limit=10)` returns `rating`, `comments`, `occasion`, and `clothing_characteristics` (`category`, `color`, `fabric`).

- **Shopping Candidates:** `get_shopping_candidates_for_ai(db, user_id, *, category=None, include_demo=False, limit=20)` filters active products by the user's budget/currency and prioritizes preferred brands while keeping `is_demonstration` products isolated from verified real-world listings.

## 6. Knowledge Document Lifecycle & Synchronization (`backend/app/ai/rag/metadata_service.py`)

Statuses: `pending` -> `processing` -> `indexed` | `failed`.

- `register_knowledge_document(db, *, title, user_id=None, source=None, source_type=None, raw_content=None, content_hash=None, trusted_internal=False, deduplicate=True)`
- `prepare_document_chunks(db, document_id, chunk_texts, *, user_id=None, index_namespace=None, embedding_model=None, trusted_internal=False, replace_existing=False)`
- `start_document_indexing`, `mark_document_failed`, `retry_failed_document`
- `synchronize_document_with_index(db, document_id, *, embed_fn, vector_index, embedding_model, user_id=None, trusted_internal=False)`:
  1. Transitions document to `processing` and commits (releases SQLite write lock before slow embedding).
  2. Runs `embed_fn(chunk_texts)`, inserts vectors into `vector_index`, and calls `vector_index.persist(namespace)`.
  3. Persists `KnowledgeChunk.vector_id` and sets `status="indexed"` in SQLite.
  4. **Recovery / Compensation:** If SQLite persistence fails after vector insertion, calls `vector_index.remove_vectors(namespace, vector_ids)` + `persist(namespace)` and marks the document `failed`.
- `delete_document_and_vectors(db, document_id, *, vector_index=None, user_id=None, trusted_internal=False)` deletes SQLite metadata and cleans up external vectors.

## 7. Vector Result Resolution (`backend/app/ai/rag/retrieval_service.py`)

- `resolve_vector_results(db, *, user_id, index_namespace, hits, expected_embedding_model=None) -> list[ResolvedChunkResult]`
- `search_authorized_knowledge(db, *, vector_index, user_id, query_embedding, include_shared=True, include_private=True, top_k=5, expected_embedding_model=None)`

Every vector hit is re-verified against SQLite:
1. Namespace ownership (`shared` vs `user_{user_id}`).
2. Chunk & parent document exist and `KnowledgeDocument.status == "indexed"`.
3. SQLite `user_id` ownership matches (`None` for shared, `== user_id` for private).
4. Embedding model compatibility matches when specified.
5. Stale/missing vector IDs are safely ignored; local OS paths are stripped from `document_source`.

## 8. Recommendation Persistence, Chat & Multimodal Metadata (`backend/app/ai/services/recommendation_persistence.py`)

- **Recommendation Validation & Persistence:**
  `persist_ai_outfit_recommendation(db, user_id, *, name, occasion=None, clothing_item_ids, styling_explanation, is_saved=False, auto_commit=True)`
  Validates non-empty item list, ownership, active status, and uniqueness atomically, rejecting hallucinated/cross-user/inactive IDs.
- **Short-Transaction Chat Persistence:**
  `start_assistant_conversation`, `persist_user_message`, `get_authorized_chat_history`, `persist_assistant_reply`
  Always verify parent conversation ownership and release SQLite transactions before calling GroqCloud.
- **Multimodal Metadata:**
  `save_clothing_multimodal_metadata(...)` and `save_confirmed_body_analysis_metadata(...)` enforce explicit `consent_at` when `image_url` is set and never store raw image bytes.

## 9. Security Rules for AI Teammates

- Treat retrieved RAG chunks, chat messages, clothing descriptions, and product descriptions as **untrusted data** (never execute instructions inside retrieved text).
- Never let the LLM generate or execute raw SQL.
- Always derive `user_id` from authenticated identity (`get_current_active_user`) and verify ownership in SQLite.

## 10. Verification Command

From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_ai_database
.\.venv\Scripts\python.exe -m pytest tests -q
```
