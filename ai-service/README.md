# StyleSense AI Service

Standalone FastAPI service for GroqCloud-backed fashion assistant work. The
selected initial chat model is `openai/gpt-oss-120b`. This service is separate
from both `mock-api/` and the production `backend/`.

## Service boundaries and local ports

- Production backend: `http://127.0.0.1:8000` (`/api/v1`, Bearer auth).
- Standalone mock API: `http://127.0.0.1:8001` (`/api`, cookie auth, simulated AI).
- AI service: `http://127.0.0.1:8002` (private service-to-service API).

The AI service does not call the mock API and must not use its fictional
identifiers for production writes. Mock requests and fixtures may be used as
development examples and evaluation inputs. When the real backend is ready, it
should send the authenticated user's bounded context and authorized history to
this service; the backend remains responsible for ownership checks and
persisting validated results.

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

Response: `{ "reply": "...", "model": "openai/gpt-oss-120b" }`.
`knowledge_context` is an injection point for the future RAG retriever; an
actual FAISS/RAG implementation is not included in this chat slice.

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
- `GROQ_TIMEOUT_SECONDS`: provider timeout in seconds (default `30`).
- `AI_SERVICE_SECRET`: required shared secret for internal API calls.
