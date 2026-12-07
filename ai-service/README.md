# StyleSense AI Service

Standalone FastAPI service for GroqCloud-backed fashion assistant work. Text
chat uses `openai/gpt-oss-120b`; image requests use `qwen/qwen3.8-27b`. Both
models use the same server-side `GROQ_API_KEY`. This service is separate
from both `mock-api/` and the production `backend/`.

## Service boundaries and local ports

- Production backend: `http://127.0.0.1:8000` (`/api/v1`, Bearer auth).
- Standalone mock API: `http://127.0.0.1:8001` (`/api`, cookie auth, simulated AI).
- AI service: `http://127.0.0.1:8002` (private service-to-service API).

The AI service does not call the mock API and must not use its fictional
identifiers for production writes. Mock requests and fixtures may be used as
development examples and evaluation inputs. The production backend should send
the authenticated user's bounded context and authorized history to this
service; the backend remains responsible for ownership checks and persisting
validated results.

The FastAPI backend (`/api/v1/assistant/*` and `/api/v1/closet/{item_id}/analyze`)
now delegates text generation, vision inference, and shared RAG retrieval to this
service via `StandaloneAIServiceClient` (`X-AI-Service-Secret`). Responsibility
boundaries remain strict: the backend owns authentication, SQLite user data,
image authorization, and short-transaction persistence; this service owns Groq
generation (`openai/gpt-oss-120b` text, `qwen/qwen3.8-27b` vision), FastEmbed
embeddings (`BAAI/bge-small-en-v1.5`, 384d), and the shared FAISS index. Avoid
calling Groq directly from the backend or browser.

### Knowledge Corpus Status & Ingestion Workflow

All seven files in `ai-service/data/knowledge/*.json` are currently empty
(`0` bytes) placeholders reserved for teammate-approved editorial/fashion
guides. Until an approved corpus is populated:

1. Populate `ai-service/data/knowledge/*.json` with structured fashion guide
   records (`title`, `source`, `topic`, `content`).
2. Trigger indexing via `POST /internal/knowledge/ingest` (with
   `X-AI-Service-Secret`) or run ingestion inside an isolated script targeting
   `RAG_INDEX_DIR` (`data/vector_store/shared` by default); vector replacement is
   atomic (`index.faiss` + `metadata.json`).
3. Do not commit generated `.faiss` files or model caches (`.gitignore`).

## Local setup

From `ai-service/` in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create `ai-service/.env` from `.env.example` without overwriting an existing
file. Set `GROQ_API_KEY` to a server-side Groq key and set `AI_SERVICE_SECRET`
to a random shared secret. Keep `.env` out of Git. Generate a development
secret with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

Start the AI service on its dedicated port:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Liveness: `GET http://127.0.0.1:8002/health`.

## Internal assistant endpoint

`POST /assistant/chat` requires `X-AI-Service-Secret`. It accepts:

```json
{
  "message": "What could I wear to an outdoor dinner?",
  "history": [],
  "user_context": {
    "style_dna": {"preferred_colors": ["olive", "cream"]},
    "preferences": {"preferred_fabrics": ["linen"]},
    "wardrobe_summary": {"items": []}
  },
  "knowledge_context": []
}
```

Response: `{ "reply": "...", "model": "openai/gpt-oss-120b", "sources": [] }`.
The assistant retrieves up to `RAG_TOP_K` shared knowledge chunks and includes
their titles, sources, chunk positions, and similarity scores in `sources`.
Any `knowledge_context` sent by the authenticated backend is also provided to
the model, but is not added to or persisted in the shared FAISS index.

An optional `image_url` changes the chat generation model to
`qwen/qwen3.8-27b`; text-only requests continue using the configured chat
model. The request's `message` is also sent as the visual question. For
example:

```json
{
  "message": "Describe the visible jacket and suggest a matching color.",
  "image_url": "https://res.cloudinary.com/stylesense/image/upload/sample.jpg",
  "history": [],
  "user_context": {},
  "knowledge_context": []
}
```

## Image-only analysis endpoint

`POST /vision/analyze` requires the same `X-AI-Service-Secret` and Groq API
key. It supports image-to-text analysis outside a chat turn. The image can be
a base64 JPEG, PNG, or WebP data URL, or an HTTPS URL whose host is in
`VISION_ALLOWED_IMAGE_HOSTS` (Cloudinary is the default). Images are limited
to 5 MiB by default. Example request:

```json
{
  "prompt": "List the visible clothing items, colors, and patterns.",
  "image_url": "https://res.cloudinary.com/stylesense/image/upload/sample.jpg"
}
```

Response: `{ "description": "...", "model": "qwen/qwen3.8-27b" }`.
The endpoint and assistant image path send the image to Groq for inference;
they do not save it. Do not send `private://` references or a user's image
unless the backend has authorized access and provided a URL or data URL that
the AI service accepts.

## Shared fashion knowledge RAG

RAG uses FastEmbed with `BAAI/bge-small-en-v1.5` (384 dimensions) and a local
FAISS inner-product index over normalized vectors. The index is shared fashion
knowledge only. The service does not receive user IDs and does not index
private wardrobe documents. The production backend must continue to enforce
private document ownership using its existing RAG metadata and retrieval
services.

The first embedding operation downloads the selected FastEmbed model to the
local model cache. The checked-in `data/knowledge/` directory is the startup
source; non-empty `.json`, `.md`, and `.txt` files are read as documents. Empty
placeholder files are skipped. The service builds the initial index on the
first RAG request when this directory contains documents. Add or replace
documents through the protected ingestion endpoint:

```http
POST /knowledge/ingest
X-AI-Service-Secret: <server-side shared secret>
Content-Type: application/json
```

```json
{
  "documents": [
    {
      "title": "Linen care",
      "source": "fashion-guides/linen-care-v1",
      "content": "Wash linen with similar colors using a gentle cycle..."
    }
  ]
}
```

Each ingestion request **replaces the complete shared index** with the
documents in that request. Send the full approved corpus each time. The request
is limited to 100 documents and 500,000 combined characters. A successful
response reports document and chunk counts and the embedding model. Failed
embedding or persistence leaves the previously published index available.

`GET /knowledge/status` returns the current number of indexed chunks and
embedding model. Both knowledge endpoints require the same internal service
secret as `/assistant/chat`. They are not intended for direct browser use.

The persistent FAISS index and metadata are stored under
`data/vector_store/shared/` by default and are ignored by Git. The embedding
manager checks the configured model's output dimension before using it. It
produces normalized float32 passage and query vectors, so FAISS inner-product
search acts as cosine similarity. The default dimension of 384 is compatible
with the backend's vector-index default; the services still keep separate
indexes and metadata. Changing the embedding model or dimension requires a
complete AI-service re-ingestion.

The mock API's assistant contract is separate: it creates a conversation at
`POST /api/conversations`, then accepts `{"content": "..."}` at
`POST /api/conversations/{conversation_id}/messages`. That endpoint returns a
simulated response and does not call this service. See the mock API README for
its response fields and cookie-auth behavior.

### Verified mock payload references

These schemas were read from the mock API OpenAPI document and its Pydantic
models. They are development references, not production identifiers:

- Assistant message body: `{"content": "...", "image_url": null}`. Content is
  required and limited to 1,000 characters. The mock response has
  `conversation_id`, `user_message`, `assistant_message`, `is_mock`, and
  `source`; the assistant message is deterministic and marked mock.
- Outfit generation body: optional `name`, `occasion` (default `casual`),
  optional `clothing_item_ids` (1–15 IDs), `max_items` (1–8, default 3), and
  `is_saved` (default false). The mock route validates supplied IDs against
  the current mock user's closet and returns `is_mock: true`.
- Closet items expose `id`, `name`, `category`, `color`, `fabric`, optional
  `brand_id`, `size`, `image_url`, and `tags`. Style DNA exposes
  `user_type`, `preferred_colors`, `style_description`, and `aesthetic_ids`.
- Preferences include `preferred_fabrics`, `preferred_fit`,
  `comfort_preferences`, `budget_min`, `budget_max`, `currency`, and
  `brand_ids`. Mock product prices are INR minor-unit integers and are
  fictional; never treat them as live inventory or prices.

An adapter may translate `content` to this service's `message`, and join the
mock conversation history to `history`. It should strip mock-only fields and
must never persist mock IDs into the production database. For production, the
real backend should load owned records and validate returned IDs before writes.

## Configuration

- `GROQ_API_KEY`: required for generation; never send it to a browser.
- `GROQ_CHAT_MODEL`: defaults to `openai/gpt-oss-120b`.
- `GROQ_VISION_MODEL`: defaults to `qwen/qwen3.8-27b`.
- `GROQ_TIMEOUT_SECONDS`: provider timeout in seconds (default `30`).
- `AI_SERVICE_SECRET`: required shared secret for internal API calls.
- `AI_EMBEDDING_MODEL`: FastEmbed model; its dimension must match
  `AI_EMBEDDING_DIMENSION` (384 by default).
- `AI_EMBEDDING_DIMENSION`: expected vector dimension (default `384`).
- `VISION_MAX_IMAGE_BYTES`: maximum image size accepted (default `5242880`).
- `VISION_ALLOWED_IMAGE_HOSTS`: comma-separated HTTPS image hosts (default
  `res.cloudinary.com`).
- `RAG_INDEX_DIR`, `RAG_DOCUMENTS_DIR`: service-relative or absolute paths.
- `RAG_CHUNK_SIZE`, `RAG_CHUNK_OVERLAP`: character chunking settings.
- `RAG_TOP_K`, `RAG_MIN_SCORE`: retrieval count and cosine-score threshold.
