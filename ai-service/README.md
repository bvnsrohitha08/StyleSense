# StyleSense AI Service

FastAPI service for StyleSense generative AI features. Groq credentials and model
configuration stay on the server; the browser must call the Flask API, which calls
this service over an authenticated service-to-service request.

## Local setup

Run these commands from `ai-service/` in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create `ai-service/.env` from `.env.example` without overwriting an existing
file. Set `GROQ_API_KEY` to a key from Groq and set `AI_SERVICE_SECRET` to a
random secret shared only with the Flask backend. Keep `.env` out of Git.
Generate a local service secret with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`, then place the
same value in the AI service and Flask backend environment files.

Start the service:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The liveness endpoint is `GET http://127.0.0.1:8000/health`.

## Stylist chat API

`POST /assistant/chat` is intended for the Flask backend and requires the
`X-AI-Service-Secret` header. It accepts a current user message, optional
StyleSense context, and up to the configured number of prior user/assistant
turns. The Flask route currently forwards message and history; the backend can
add authenticated Style DNA and closet context when its data services are ready:

```json
{
  "message": "What can I wear to an outdoor dinner?",
  "user_context": {
    "preferences": ["comfortable shoes", "earth tones"],
    "closet_items": []
  },
  "history": []
}
```

The response is `{ "reply": "...", "model": "openai/gpt-oss-120b" }`.
The backend is responsible for authentication, user data ownership, and storing
conversation history. Do not expose this internal endpoint or its shared secret
to the frontend.

## Configuration

- `GROQ_API_KEY`: required for model calls.
- `GROQ_CHAT_MODEL`: defaults to `openai/gpt-oss-120b`.
- `AI_SERVICE_SECRET`: required for authenticated internal requests.
- `GROQ_TIMEOUT_SECONDS`: provider request timeout (default `30`).
- `MAX_CHAT_MESSAGE_CHARS`: message size limit (default `4000`).
- `MAX_HISTORY_MESSAGES`: prior turn limit (default `12`).
