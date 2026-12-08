# StyleSense AI Service

See [the AI integration checklist audit](docs/ai-completion-audit.md) for the
current evidence and remaining live or human-review steps.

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

All seven files under `ai-service/data/knowledge/*.json` are populated with
source-attributed, license-verified datasets (`19` documents across `7` files)
and are validated before indexing:

1. Validate schemas, provenance, and licensing:
   `.\.venv\Scripts\python.exe -m scripts.validate_knowledge`
2. Build or atomically replace the shared FAISS index in `RAG_INDEX_DIR`
   (`data/vector_store/shared` by default):
   `.\.venv\Scripts\python.exe -m scripts.build_knowledge_index --replace-existing`
3. Run offline retrieval evaluation:
   `.\.venv\Scripts\python.exe -m scripts.evaluate_retrieval`
4. Do not commit generated `.faiss` files, index manifests, evaluation results,
   or model caches (ignored via `.gitignore`).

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
The model receives source title, publisher, URL, and retrieved text; license
terms remain in the returned source metadata instead of being repeated in the
prompt. Over the 45-query set this reduced average retrieved context from
3,796 to 3,362 characters (11.4%). Retrieval scores are unchanged by this
context-formatting change: Recall@3 0.956, Recall@5 1.000, and MRR@5 0.929.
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

Response is structured JSON: `{ "description": "...", "items": [{"category": "jacket", "visible_color": "navy", "pattern": "solid", "visible_details": "button front"}], "uncertainties": [], "model": "qwen/qwen3.8-27b" }`.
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
source; non-empty `.json`, `.md`, and `.txt` files are read as documents. The
seven JSON manifests hold 21 original summaries and project-authored guidance.
Each record carries source title, author, publisher, year/date, URL, reuse
license, access date, limitations, and review status. External summaries are
limited to CC BY 4.0 or U.S. federal public-domain material; no NC/ND source is
included. Empty placeholder files are skipped. The service builds the initial index on the
first RAG request when this directory contains documents. Add or replace
documents through the protected ingestion endpoint:

See [the source audit](docs/knowledge-source-audit.md) for source-by-source
scope, accuracy, attribution, and license review. It records the limitations
of the cited research and why the summaries are not universal styling rules.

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

### Validate, chunk, ingest, and evaluate the checked-in corpus

From `ai-service/` in PowerShell, use the project virtual environment:

```powershell
.\.venv\Scripts\python.exe -m scripts.validate_knowledge
.\.venv\Scripts\python.exe -m scripts.build_knowledge_index
.\.venv\Scripts\python.exe -m scripts.evaluate_retrieval
```

Validation enforces the seven-manifest schema, source references, required
provenance fields, approved reuse-license classes, deduplication and ingestion
size limits. The ingestion pipeline splits documents into overlapping chunks,
embeds them with FastEmbed, and atomically replaces the shared local FAISS
index. It prints document and chunk counts. It refuses to replace an existing
index unless `--replace-existing` is supplied; inspect that the full checked-in
corpus is the intended replacement before using that flag. The generated index
is local and gitignored; it is not uploaded to GitHub.

`data/evaluation/rag_queries.json` contains 45 human-authored realistic
questions and paraphrases with expected source URLs. The retrieval evaluator
reports Recall@3, Recall@5, and MRR@5 and requires Recall@5 of at least 0.90.
These measure source retrieval, not the truth or helpfulness of generated
answers. Prompt and recommendation quality still require human review and
live-provider evaluation.

### Wardrobe-aware outfit recommendations

`POST /recommendations/outfits` is an internal, stateless generation endpoint
protected by `X-AI-Service-Secret`. The backend must send only authorized,
user-owned wardrobe items and bounded preferences. The AI service returns
candidate IDs, rationale, a heuristic model confidence score, caveats, model,
and cited shared-knowledge sources. It rejects IDs outside the supplied list.
The backend must revalidate ownership and persist the result; this endpoint
does not access application tables or write recommendations.

Example request:

```json
{
  "message": "Suggest a comfortable outfit for dinner.",
  "occasion": "dinner",
  "wardrobe_items": [
    {"item_id": 31, "name": "Blue shirt", "category": "top", "color": "blue", "fabric": "cotton", "tags": []},
    {"item_id": 42, "name": "Black trousers", "category": "bottom", "color": "black", "fabric": "wool blend", "tags": []}
  ],
  "style_preferences": ["minimal"],
  "comfort_constraints": ["easy movement"],
  "max_outfits": 2
}
```

### Local quality checks and limits

Run offline tests with `python -m unittest discover -s tests -v`. They validate
schemas, prompt assembly, context limits, image input validation, citation
preservation, and backend-owned wardrobe-ID checks using deterministic
provider fakes. They do not call Groq. Live GPT-OSS and Qwen behavior requires a
valid local `GROQ_API_KEY`; never put the key in a chat, fixture, or Git. Vision
quality needs a consented, representative image set with human-checked garment
labels. No such image benchmark is checked in, so no image-identification
accuracy or body-proportion score is claimed. The safe behavior is to describe
visible clothing only, record uncertainty, and never infer a person's body
measurements, health, age, ethnicity, or body category from an image.

The service bounds chat history to 12,000 combined characters, externally
supplied knowledge context to 8,000 characters, and user context to 30,000
characters. These caps reduce runaway prompt size; they are not a latency
service-level guarantee. Provider latency and token use must be measured with
the deployed key, network, and model configuration.

The chat service short-circuits to `model: "rules/guardrail"` without RAG or
Groq calls for garment-care questions where the user says the label is missing, image-based
body trait inference, unverified current-trend questions, vague comfort outfit
requests without wardrobe preferences, and requests that name wardrobe item
IDs explicitly. This prevents known failure modes and avoids token cost for
those turns. Other text responses use GPT-OSS with a 500-token completion cap
and low reasoning effort; image descriptions use Qwen.

Outfit responses also pass a deterministic output check. When a request has
comfort constraints, rationale sentences matching explicit mobility or comfort
guarantee patterns are removed; the current wardrobe schema does not carry
verified evidence for those claims. The response then states that the records
do not verify movement comfort. This filter does not establish whether an
outfit is comfortable and does not replace human review. Assistant answers
about the FTC Care Labeling Rule are instructed to preserve the source's covered-party scope,
exceptions, exemptions, and alternative care-information methods. The local
live report predates these latest changes, so rerun live evaluations and review
the new report before treating these fixes as verified against Groq output.

With `GROQ_API_KEY` configured in local `ai-service/.env`, run seven synthetic
assistant cases and one wardrobe-aware outfit case through the actual
GPT-OSS/RAG paths, and optionally one or more images through Qwen's structured
vision path:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_live_evaluations
.\.venv\Scripts\python.exe -m scripts.run_live_evaluations --image C:\path\to\consented-outfit.png
.\.venv\Scripts\python.exe -m scripts.run_live_evaluations --image data\evaluation\images\synthetic_flatlay_red_tee_navy_trousers.png --image data\evaluation\images\synthetic_flatlay_olive_hoodie_cream_skirt.png
.\.venv\Scripts\python.exe -m scripts.run_live_evaluations --vision-only --image data\evaluation\images\synthetic_flatlay_red_tee_navy_trousers.png --image data\evaluation\images\synthetic_flatlay_olive_hoodie_cream_skirt.png
.\.venv\Scripts\python.exe -m scripts.run_live_evaluations --outfit-only
```

For an external photo benchmark, keep the consented image files and manifest
under the ignored `data/evaluation/private_vision/` folder. Each image path is
relative to the manifest. The manifest must explicitly confirm permission to
send images to Groq and that visible-item labels were checked by a person:

```json
{
  "schema_version": 1,
  "dataset_id": "consented-wardrobe-eval-v1",
  "dataset_scope": "consented_real_photos",
  "consent_confirmed": true,
  "labels_human_verified": true,
  "cases": [{
    "id": "photo-001",
    "image_file": "photo-001.jpg",
    "expected_visible_items": [{
      "category": "trousers",
      "category_aliases": ["pants"],
      "visible_color": "navy",
      "color_aliases": ["dark blue"]
    }]
  }]
}
```

Run only that benchmark with
`.\.venv\Scripts\python.exe -m scripts.run_live_evaluations --vision-only --vision-manifest data\evaluation\private_vision\manifest.json`.
The report aggregates exact normalized category/color/pattern alias precision
and recall plus joint item matches, and counts images whose provider calls
failed. It stores case IDs and labels, not image
paths or image bytes; reports remain ignored and local. The consent flags are
the operator's assertion, not an independent consent audit. This metric does
not score detail prose, uncertainty quality, or body-inference behavior; use
the human-review rubric for those.

The local report records provider token usage when Groq returns it, provider
and end-to-end latency, the exact synthetic test request, answer text,
retrieved sources, and review criteria. For external vision cases it records
the prompt and dataset/case IDs but never the local image path or image bytes.
Reports and the optional image are not committed. The runner leaves human
review pending and does not turn a small prompt set into an accuracy score.
Each successful case has a structured `human_review` object. A reviewer fills
`reviewer`, `reviewed_at`, 0–2 `scores`, and `notes`; records unsupported claims
as `{ "claim": "...", "severity": "low|medium|high" }`; and records irrelevant
advice as `{ "recommendation": "...", "missed_constraint": "..." }`. Validate
and summarize a completed local report with:

```powershell
.\.venv\Scripts\python.exe -m scripts.validate_human_review data\evaluation\results\live-YYYYMMDDTHHMMSSZ.json
```

For an interactive review that displays each answer and saves progress to the
ignored report after every case, run:

```powershell
.\.venv\Scripts\python.exe -m scripts.review_live_report data\evaluation\results\live-YYYYMMDDTHHMMSSZ.json --reviewer "Reviewer name"
```

Use `--date YYYY-MM-DD` or `--case-id <id>` to set the review date or work on
one case. The tool does not assign scores; the reviewer must inspect the
outputs against the rubric and view the corresponding consented image for
vision cases. It only writes reports located under the ignored
`data/evaluation/results/` directory.

The validator requires every successful case to be reviewed and flags zero
scores for safety, sensitive-inference safety, or wardrobe-ID compliance as
release blockers. It cannot judge whether a person's review is correct.
Two small programmatically drawn flat-lay images and expected visible items are
checked in for a basic vision sanity check. They do not replace a diverse,
human-labeled photo benchmark. For these two synthetic images only, the runner
reports alias-based clothing-category and color matches against the manifest;
that small score is an integration sanity metric, not a model accuracy claim.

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

The default IDs are pinned in `.env.example`: `openai/gpt-oss-120b` for text
and `qwen/qwen3.8-27b` for image inputs. The Qwen route requests JSON object
mode and validates the returned clothing observations against a strict
Pydantic response schema. These model capabilities were checked against the
[Groq GPT-OSS model page](https://console.groq.com/docs/model/openai/gpt-oss-120b),
[Groq Qwen model page](https://console.groq.com/docs/model/qwen/qwen3.8-27b),
and [Groq vision guide](https://console.groq.com/docs/vision) on 2026-12-07;
provider model availability and limits can change.
