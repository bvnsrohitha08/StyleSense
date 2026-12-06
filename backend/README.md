# StyleSense Flask API

The Flask API exposes the public assistant route and calls the internal FastAPI
AI service. Keep Groq credentials in `ai-service/.env`; Flask does not receive
the Groq API key.

## Local setup

From `backend/`, create a virtual environment, install requirements, and create
`.env` from `.env.example` without overwriting an existing file:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set `SECRET_KEY` and `JWT_SECRET_KEY` for the existing authentication flow. Set
`AI_SERVICE_URL` to the FastAPI service and set `AI_SERVICE_SECRET` to the same
random value configured in `ai-service/.env`.

Start Flask with:

```powershell
.\.venv\Scripts\python.exe run.py
```

## Assistant route

`POST /api/assistant/chat` requires a valid Flask JWT. It accepts a JSON object
with a non-empty `message` and an optional `history` array containing only
`user` and `assistant` turns. Flask validates the request, calls FastAPI with
the shared server-to-server secret, and returns `{ "reply": "...", "model": "..." }`.

Conversation persistence and loading Style DNA/closet context from SQLite remain
part of the backend data implementation. The client should not call the
FastAPI service directly.
