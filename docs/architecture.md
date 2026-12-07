# StyleSense System Architecture

## 1. Service Boundaries

StyleSense enforces strict trust and persistence boundaries across its runtime components:

1. **Frontend (`frontend/`, React + Vite + Tailwind, port `5173`)**
   - Communicates exclusively with `http://127.0.0.1:8000/api/v1` (Real mode) or `http://127.0.0.1:8001/api` (Mock mode).
   - Never communicates directly with AI Service port `8002` and never holds `GROQ_API_KEY`, `AI_SERVICE_SECRET`, or `JWT_SECRET_KEY`.
2. **Production Backend (`backend/`, FastAPI + SQLAlchemy + Alembic + SQLite, port `8000`)**
   - Sole owner of user accounts, password hashing (`bcrypt`), JWT signing/verification (`HTTPBearer`), ownership checks, consent verification, and all 19 SQLite tables.
   - Exposes `35` OpenAPI paths (`64` route operations) under `/health*` and `/api/v1/*`.
   - Orchestrates AI requests to `ai-service` via `app/services/ai_client_service.py::StandaloneAIServiceClient` (`POST /assistant/chat` and `POST /vision/analyze` with `X-AI-Service-Secret`).
3. **Standalone AI Service (`ai-service/`, FastAPI + Groq SDK + FastEmbed + FAISS, port `8002`)**
   - Stateless with respect to SQLite and user accounts; holds `GROQ_API_KEY` and shared fashion knowledge FAISS indexes (`data/vector_store/shared`).
   - Enforces internal header authentication (`X-AI-Service-Secret`), input length bounds (`4000` chars message, `20` turns history, `30000` chars user_context, `8 x 4000` knowledge_context), image reference validation, model routing (`openai/gpt-oss-120b` text vs `qwen/qwen3.8-27b` vision), and atomic FAISS index swaps.
4. **Standalone Mock API (`mock-api/`, FastAPI, port `8001`)**
   - Independent in-memory development server using HttpOnly cookies and synthetic fixture data.

## 2. Assistant Turn Transaction & Failure Policy

To ensure SQLite locks are never held open during slow upstream network calls and retries do not corrupt state:

1. **Transaction 1 (Short DB Read + User Turn Persist):** Verify JWT identity, conversation ownership, and optional `image_url` authorization against SQLite (`BodyAnalysis` / `ClothingItem`). Gather bounded user context and recent history (excluding hashes, emails, unconfirmed body analyses, and unauthorized `private://` URLs). Persist or reuse trailing idempotent `user` message, commit, and release the SQLite transaction.
2. **External AI Call (Outside DB Transaction):** `StandaloneAIServiceClient.chat()` sends `POST /assistant/chat` to `AI_SERVICE_URL` with `X-AI-Service-Secret`. Upstream timeouts (`504`), missing config (`503`), auth/provider/malformed errors (`502`) abort without writing fabricated assistant rows.
3. **Transaction 2 (Short DB Write):** Persist validated `assistant` message inside a second short atomic transaction and return `reply`, `model`, `sources[]`, and `retrieved_context`.
   - *Limitation:* RAG `sources[]` are returned live on each turn response (`AssistantChatTurnResponse.sources`) and are not currently stored in a separate message-citations column (preserved zero-drift compatibility with migration `35fafb09b3c0`).

## 3. Image Authorization & Vision Flow

1. Client attaches an HTTPS/Cloudinary URL or bounded `<=5 MiB` `data:image/{png,jpeg,webp}` URI on `POST /api/v1/closet/{item_id}/analyze` or `POST /api/v1/assistant/chat`.
2. Backend `image_storage_service.py` rejects `private://` references, non-HTTPS URLs, URLs with credentials/ports/fragments, unapproved external hosts outside `VISION_ALLOWED_IMAGE_HOSTS`, and any cross-user or unconfirmed body-analysis image URL (`authorize_user_image_reference`).
3. Only after backend authorization does `StandaloneAIServiceClient` forward `image_url` to AI Service `/vision/analyze` or `/assistant/chat`.
4. AI Service independently re-validates scheme, host, format magic bytes (`PNG`/`JPEG`/`WebP`), and size before calling `qwen/qwen3.8-27b`. *(Note: Remote URL header/content-length enforcement prior to upstream fetch does not replace CDN/bucket access controls or backend ownership verification.)*

## 4. Database Migrations & Backup Workflow

- Alembic head revision: `35fafb09b3c0` (`19` tables, `PRAGMA foreign_keys = ON`, `WAL` mode).
- Back up SQLite safely before schema operations with `backend/scripts/backup_db.py` (or SQLite online backup API); run isolated CI/test verification via temporary SQLite paths so `backend/data/database/stylesense.db` stays clean.
