# StyleSense Deployment & Container Guide

## 1. Local Container Orchestration (`docker-compose.yml`)

`docker-compose.yml` defines three networked services matching the production topology:

1. **`ai-service`** (internal port `8002`, `expose: ["8002"]` — not published directly to host/browser)
   - Persistent volumes: `stylesense_vector_store:/app/data/vector_store` and `stylesense_fastembed_cache:/app/.cache/fastembed`.
   - Healthcheck: `GET http://127.0.0.1:8002/health`.
2. **`backend`** (host `127.0.0.1:8000 -> 8000`, `depends_on: ai-service (service_healthy)`)
   - Internal addressing: `AI_SERVICE_URL=http://ai-service:8002` with matching `${AI_SERVICE_SECRET}`.
   - Runs `alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000`.
   - Persistent volume: `stylesense_sqlite_data:/app/data/database`.
3. **`frontend`** (host `127.0.0.1:5173 -> 80`, `nginx:1.27-alpine`, `depends_on: backend (service_healthy)`)
   - Built with build args `VITE_API_BASE_URL` (browser-facing backend URL, e.g. `http://127.0.0.1:8000/api/v1`) and `VITE_ENABLE_DEV_AUTH_MOCK=false`.

### Build Exclusions (`.dockerignore`)

`backend/.dockerignore`, `ai-service/.dockerignore`, and `frontend/.dockerignore` exclude `.env`, `.venv/`, `node_modules/`, `dist/`, `.cache/`, SQLite `.db` files, `.faiss` vector stores, private user documents, tests, and logs so images stay reproducible and secret-free.

## 2. Production Security & Fail-Closed Behavior

When `APP_ENV=production`:
- `backend/app/config.py::validate_production_config()` fails startup unless `JWT_SECRET_KEY` is strong and non-placeholder (`>= 32` characters), `DATABASE_URL` is non-memory, and `CORS_ORIGINS` contains explicit `http://` or `https://` origins (no wildcard `*`).
- OpenAPI/Swagger routes (`/docs`, `/redoc`, `/openapi.json`) default to disabled unless explicitly enabled (`ENABLE_DOCS=true`).
- If `AI_SERVICE_SECRET` or `AI_SERVICE_URL` is unconfigured, assistant/vision endpoints fail closed (`503 AI_PROVIDER_NOT_CONFIGURED`) without returning fabricated responses.

## 3. Cloud Blueprint (`render.yaml`)

`render.yaml` provides a starter Render blueprint mirroring the three services:
- `stylesense-ai-service` (`pserv` internal service with persistent disk `/app/data/vector_store`)
- `stylesense-backend` (`web` service with persistent disk `/app/data/database` and Alembic migration start command)
- `stylesense-frontend` (`static` SPA with `/* -> /index.html` rewrite)

All sensitive values (`GROQ_API_KEY`, `JWT_SECRET_KEY`, `AI_SERVICE_SECRET`, `AI_SERVICE_URL`, `CORS_ORIGINS`, `VITE_API_BASE_URL`) are marked `sync: false` for environment injection.

## 4. Known Runtime Note

- Docker CLI (`docker` / Docker Engine) was not installed on the local Windows integration verification host (`DOCKER_NOT_AVAILABLE`), so container runtime builds and multi-container boot were statically validated (YAML parsing, `.dockerignore` hygiene, `APP_ENV=production` fail-closed tests) rather than executed inside Docker containers.
