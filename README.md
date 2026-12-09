# StyleSense

**A wardrobe-first, AI-powered personal styling platform.**

StyleSense helps people make better use of the clothes they already own, discover outfits suited to their preferences, and plan intentional purchases. It combines a responsive web application, a user-scoped REST API, and an independent multimodal AI service with retrieval-augmented generation (RAG).

[![Live demo](https://img.shields.io/badge/Live%20Demo-StyleSense-56735A?style=for-the-badge)](https://style-sense-seven.vercel.app)
[![CI](https://github.com/bvnsrohitha08/StyleSense/actions/workflows/ci.yml/badge.svg)](https://github.com/bvnsrohitha08/StyleSense/actions/workflows/ci.yml)

![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-4-06B6D4?logo=tailwindcss&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-LLM-F55036)
![FAISS](https://img.shields.io/badge/FAISS-Vector%20Search-4B5563)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

**Academic team project · Full-stack engineering · Applied AI · Cloud deployment**

## Contents

- [Overview](#overview)
- [Features](#features)
- [Demo and screenshots](#demo-and-screenshots)
- [Architecture](#architecture)
- [AI and RAG pipeline](#ai-and-rag-pipeline)
- [Technology stack](#technology-stack)
- [Repository structure](#repository-structure)
- [Getting started](#getting-started)
- [Environment variables](#environment-variables)
- [API reference](#api-reference)
- [Database and migrations](#database-and-migrations)
- [Testing and CI](#testing-and-ci)
- [Deployment](#deployment)
- [Security and privacy](#security-and-privacy)
- [Known limitations and roadmap](#known-limitations-and-roadmap)
- [Team and contributions](#team-and-contributions)
- [Further documentation](#further-documentation)

## Overview

Choosing an outfit or shopping for new clothes often involves fragmented information: wardrobe contents, personal aesthetics, comfort, occasions and budget. StyleSense brings these together in a single experience.

The project demonstrates:

- A responsive React application with authenticated, stateful workflows.
- A modular FastAPI backend that owns account data, wardrobe data and business validation.
- An independent AI service for language generation, garment vision and fashion knowledge retrieval.
- Practical safeguards around AI-generated item IDs, shopping claims, account isolation and degraded-service behavior.
- Reproducible database migrations, automated verification and container-based deployments.

## Features

| Module | Capabilities |
| --- | --- |
| Authentication and profile | Registration, email/password login, JWT sessions, profile updates, logout and email-based password recovery. |
| Style DNA | Personal aesthetic, color palette, style preferences and optional consent-gated body analysis. |
| Preferences | Fit, fabrics, comfort priorities, preferred brands and budget ranges. |
| Digital closet | Add, edit, filter and organize owned garments, with authenticated Cloudinary image delivery. |
| AI garment analysis | Structured visual descriptions, garment attributes and uncertainties from image input. |
| Outfit recommendations | Occasion-aware combinations of owned clothing, explanations, saving and feedback; explicit rule-based fallback when needed. |
| Fashion assistant | Multi-turn styling conversations grounded in wardrobe context and retrieved fashion knowledge; optional authorized image input. |
| Intelligent shopping | Wardrobe gap analysis, outfit completion, capsule ideas, budget allocation, overlap awareness, saved concepts and external store search links. |
| Catalog and wishlist | Authorized catalog architecture, product filtering and wishlist notes/status when eligible product records exist. |
| Outfit calendar | Schedule and reschedule outfits, browse a monthly calendar and manage upcoming looks. |
| Dashboard and settings | Personalized summaries, navigation, account management and style identity. |

Shopping concepts are **ideas**, not verified live product listings. Estimated budget allocations are not merchant prices. Amazon, Myntra and AJIO search links help users explore stores; direct marketplace product feeds require authorization and are not enabled by default.

## Demo and screenshots

| Service | Address |
| --- | --- |
| Web application | [Open StyleSense](https://style-sense-seven.vercel.app) |
| Backend health | [FastAPI health](https://stylesense-backend-2uij.onrender.com/health) |
| AI health | [AI service health](https://stylesense-ai-service.onrender.com/health) |

These are the project team's reported deployment endpoints. Free-hosted services may take time to wake. A health response confirms liveness, not successful inference or the correctness of every feature.

### Suggested demo walkthrough

1. Register or log in and complete Style DNA and preferences.
2. Add several garments with images to the closet.
3. Generate an outfit for a specific occasion and save a result.
4. Ask the fashion assistant to style garments already in the closet.
5. Create a shopping plan with a budget, inspect the suggested concepts and open a store search link.
6. Schedule an outfit in the calendar and review profile/settings.

<!-- SCREENSHOT PLACEHOLDERS: Add genuine, anonymized project screenshots to docs/screenshots/ and replace the rows below with Markdown images. Do not publish account information or reset links. -->
| Screen | Screenshot to add |
| --- | --- |
| Dashboard and Style DNA | Dashboard overview and preference selection |
| Digital closet | Closet grid and garment analysis |
| AI assistant and outfits | Grounded chat and generated outfit cards |
| Shopping and calendar | Budget plan, saved concepts and monthly planner |

## Architecture

```mermaid
flowchart TD
    U["User browser"] --> F["React + Vite frontend"]
    F -->|"HTTPS /api/v1 + JWT"| B["FastAPI backend"]
    B --> D[("SQLite / SQLAlchemy")]
    B -->|"HTTPS or internal HTTP + shared secret"| A["FastAPI AI service"]
    B --> C["Cloudinary images"]
    B --> E["Brevo recovery email"]
    A --> G["Groq text and vision"]
    A --> V[("FAISS knowledge index")]
    A --> M["FastEmbed model"]
```

| Service | Local port | Responsibility |
| --- | --- | --- |
| [Frontend](frontend/) | 5173 | UI, routing, API clients, form handling and authentication state. |
| [Backend](backend/) | 8000 | REST endpoints under /api/v1, authentication, persistence, ownership checks and AI orchestration. |
| [AI service](ai-service/) | 8002 | Groq text/vision inference, knowledge ingestion, embeddings, retrieval and structured generation. |
| [Mock API](mock-api/) | 8001 | Independent in-memory development server under /api, with simulated data and cookie authentication. |

The browser calls the backend, not the AI service directly. The backend provides user-scoped context and validates generated results before storing them. AI inference should not hold long-lived database transactions. The mock service is an alternative development target, not an implicit real-mode fallback.

## AI and RAG pipeline

RAG combines a curated fashion knowledge corpus with relevant user context rather than relying on an ungrounded language model alone.

```mermaid
flowchart TD
    K["Curated knowledge documents"] --> L["Validate and load documents"]
    L --> S["Split into overlapping chunks"]
    S --> E["FastEmbed passage vectors"]
    E --> I[("FAISS + source metadata")]
    Q["User styling request"] --> X["Build authorized wardrobe context"]
    Q --> QE["Embed retrieval query"]
    QE --> I
    I --> T["Relevant source chunks"]
    T --> P["Construct grounded prompt"]
    X --> P
    P --> G["Groq language model"]
    G --> B["Validate result and owned IDs"]
    B --> R["Response with explanations and sources"]
```

| Component | Configuration in main |
| --- | --- |
| Text generation | `openai/gpt-oss-120b` |
| Vision model | `qwen/qwen3.8-27b` |
| Embedding model | `BAAI/bge-small-en-v1.5` (384 dimensions) |
| Vector store | FAISS, shared index in `ai-service/data/vector_store/shared` |
| Corpus | `ai-service/data/knowledge` |
| Retrieval defaults | Chunk size 900, overlap 140, top-k 5, minimum score 0.25 |

Startup validates and builds the shared index when absent, or reuses an existing valid index. The embedding model is warmed at startup. The corpus retains source metadata and provenance. Model IDs are configurable and depend on provider availability.

Vision is a separate multimodal inference path. Shopping planning and outfit generation return structured suggestions; the backend checks owned item references and budget constraints. AI outputs are not guaranteed accurate, and fallback responses are identified rather than presented as successful live inference.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, Vite 8, Tailwind CSS 4, React Router, Axios, React Hook Form, Framer Motion, Lucide |
| Backend | Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, Alembic, SQLite, bcrypt, JWT |
| AI | GroqCloud, GPT-OSS, Qwen vision, FastEmbed, FAISS, ONNX Runtime |
| Integrations | Cloudinary authenticated image storage, Brevo transactional email |
| Infrastructure | Docker, Docker Compose, GitHub Actions, Render, Vercel |
| Verification | Pytest, unittest, ESLint, Vite build, health checks, SQLite backup/restore checks |

## Repository structure

```text
StyleSense/
├── frontend/             # React application
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── features/
│   │   ├── pages/
│   │   ├── routes/
│   │   └── services/
│   └── tests/
├── backend/              # REST API and database
│   ├── app/
│   ├── migrations/
│   ├── scripts/
│   ├── seeds/
│   └── tests/
├── ai-service/           # Independent inference and RAG service
│   ├── app/
│   ├── data/
│   ├── scripts/
│   └── tests/
├── mock-api/             # Development-only mock service
├── docs/                 # Architecture, contracts and database guides
├── postman/              # API development resources
├── scripts/              # PowerShell setup/start/stop helpers
├── .github/workflows/    # CI
├── docker-compose.yml
├── render.yaml
└── CONTRIBUTING.md
```

## Getting started

### Prerequisites

- Git, Python and Node.js/npm.
- CI uses Python 3.14 and Node.js 24; backend and AI Dockerfiles use Python 3.12-slim.
- Docker with Linux containers is recommended when native FAISS cannot load.
- A Groq API key for live inference, Cloudinary credentials for garment images, and a verified Brevo sender/API key for password recovery.

Clone the repository:

```bash
git clone https://github.com/bvnsrohitha08/StyleSense.git
cd StyleSense
```

### Option A — Native development (Windows PowerShell)

Run a dependency/environment check first:

```powershell
powershell -NoProfile -File scripts/setup.ps1 -CheckOnly
```

From the repository root, create the configuration files **only if they do not already exist**:

```powershell
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
if (!(Test-Path ai-service/.env)) { Copy-Item ai-service/.env.example ai-service/.env }
if (!(Test-Path frontend/.env.local)) { Copy-Item frontend/.env.example frontend/.env.local }
```

Edit these files using the configuration reference below. Generate distinct strong random values for JWT and shared AI authentication; the AI secret must match in the two services.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Run each service in a separate terminal, starting from the repository root.

**Terminal 1 — AI service**

```powershell
cd ai-service
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.validate_knowledge
.\.venv\Scripts\python.exe -m scripts.start
```

**Terminal 2 — backend**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_reference_data
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 3 — frontend**

```powershell
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). On Linux/macOS, the equivalent virtual environment interpreter is `.venv/bin/python`.

The repository also includes managed PowerShell launchers (after dependencies and configuration are ready):

```powershell
powershell -NoProfile -File scripts/start-all.ps1 -Mode Real
# Alternatively, for isolated UI development:
powershell -NoProfile -File scripts/start-all.ps1 -Mode Mock
# Or run all services, targeting the real API:
powershell -NoProfile -File scripts/start-all.ps1 -Mode All -FrontendTarget Real
# Stop managed services:
powershell -NoProfile -File scripts/stop-all.ps1
```

If local PowerShell policy prevents scripts from running, use the manual commands rather than disabling organizational security controls.

### Option B — Docker Compose

Copy the root `.env.example` to `.env` if absent. Set `APP_ENV=development` for a local Compose run, strong `JWT_SECRET_KEY`, matching `AI_SERVICE_SECRET` and `GROQ_API_KEY`.

```bash
docker compose up --build -d
docker compose ps
docker compose exec backend python -m scripts.seed_reference_data
docker compose logs -f
```

The frontend and backend are published on loopback ports 5173 and 8000; the AI service is exposed only inside the Compose network at `http://ai-service:8002`. Named volumes retain SQLite data, FAISS data and embedding cache.

**Compose caveat:** the checked-in backend command overrides its Dockerfile startup script and runs migrations without reference seeding. The explicit seed command above fills that gap. The Compose environment mapping does not pass Cloudinary and Brevo credentials automatically; use a local Compose override to supply the backend variables for those integrations. Production mode additionally requires a trusted public frontend origin.

Stop without deleting named volumes:

```bash
docker compose down
```

### Real versus mock mode

| Mode | Frontend API base | Authentication and data |
| --- | --- | --- |
| Real | `http://127.0.0.1:8000/api/v1` | JWT Bearer, sessionStorage, SQLite, real backend orchestration |
| Mock | `http://127.0.0.1:8001/api` | Cookie-based, in-memory fixtures and simulated AI |

Keep `VITE_ENABLE_DEV_AUTH_MOCK=false` for real and deployed environments. Restart Vite after changing frontend environment variables.

## Environment variables

Use the tracked templates: [frontend](frontend/.env.example), [backend](backend/.env.example), [AI service](ai-service/.env.example), and [Compose](.env.example). The following lists the important settings; all secrets must be supplied privately.

### Frontend — frontend/.env.local

| Key | Local value / purpose |
| --- | --- |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000/api/v1` |
| `VITE_ENABLE_DEV_AUTH_MOCK` | `false` |

### Backend — backend/.env

| Key | Local value / purpose |
| --- | --- |
| `APP_NAME`, `APP_VERSION`, `APP_ENV`, `LOG_LEVEL` | Application metadata, development/production mode and logging |
| `DATABASE_URL` | `sqlite:///./data/database/stylesense.db` |
| `DATABASE_ECHO`, `SQLITE_BUSY_TIMEOUT_MS` | SQL logging and busy timeout (false, 5000) |
| `JWT_SECRET_KEY` | Strong random value, at least 32 characters in production |
| `JWT_ALGORITHM`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | HS256, 60 |
| `CORS_ORIGINS` | Comma-separated exact frontend origins |
| `FRONTEND_BASE_URL` | `http://localhost:5173` locally; public HTTPS frontend in production |
| `AI_SERVICE_URL` | `http://127.0.0.1:8002` locally |
| `AI_SERVICE_SECRET` | Same private value as AI service |
| `AI_SERVICE_TIMEOUT_SECONDS` | 30 by template; increase cautiously for hosted cold starts |
| `VISION_ALLOWED_IMAGE_HOSTS` | `res.cloudinary.com` |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Private garment image storage configuration |
| `EMAIL_PROVIDER` | `brevo` |
| `BREVO_API_KEY` | Transactional email API key |
| `EMAIL_API_KEY` | Optional unified key alias, takes precedence if set |
| `EMAIL_FROM_ADDRESS`, `EMAIL_FROM_NAME` | Verified sender address and display name |
| `EMAIL_TIMEOUT_SECONDS` | 15 |
| `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES` | 20 |
| `ENABLE_DOCS` | Optional override; docs disabled by default in production |
| `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL`, `AI_TIMEOUT_SECONDS` | Optional direct provider configuration; not needed for the normal standalone AI route |

### AI service — ai-service/.env

| Key | Value / purpose |
| --- | --- |
| `GROQ_API_KEY` | Private provider key |
| `AI_SERVICE_SECRET` | Same private value as backend |
| `GROQ_CHAT_MODEL` | `openai/gpt-oss-120b` |
| `GROQ_VISION_MODEL` | `qwen/qwen3.8-27b` |
| `GROQ_TIMEOUT_SECONDS` | 30 |
| `AI_EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` |
| `AI_EMBEDDING_DIMENSION` | 384 |
| `RAG_INDEX_DIR` | `./data/vector_store/shared` |
| `RAG_DOCUMENTS_DIR` | `./data/knowledge` |
| `RAG_CHUNK_SIZE`, `RAG_CHUNK_OVERLAP` | 900, 140 |
| `RAG_TOP_K`, `RAG_MIN_SCORE` | 5, 0.25 |
| `VISION_MAX_IMAGE_BYTES` | 5242880 |
| `VISION_ALLOWED_IMAGE_HOSTS` | `res.cloudinary.com` |
| `FASTEMBED_CACHE_PATH` | Optional model-cache directory, configured in Docker |

Never place provider keys or the shared AI secret in a `VITE_*` variable: Vite bundles these values into browser-accessible code. Do not commit populated environment files.

## API reference

The public backend uses `/api/v1` except for health and documentation endpoints. User endpoints require `Authorization: Bearer <access_token>` where applicable. The selected routes below are an overview; consult router definitions and local OpenAPI for request schemas and full method coverage.

| Method | Backend route (relative to /api/v1) | Purpose |
| --- | --- | --- |
| POST | /auth/register, /auth/login | Account creation and token issuance |
| GET, PUT | /auth/me | Read/update profile |
| POST | /auth/logout | Stateless logout |
| POST | /auth/forgot-password, /auth/reset-password | Request and consume reset token |
| GET | /aesthetics, /brands | Reference catalogs |
| POST | /closet/{item_id}/analyze | Analyze a user-owned garment |
| POST | /recommendations/generate | Generate outfits |
| GET | /recommendations | List outfits |
| GET, PATCH, DELETE | /recommendations/{outfit_id} | Read/update/delete outfit |
| GET, POST | /recommendations/{outfit_id}/feedback | Read or submit feedback |
| POST | /assistant/chat | Fashion conversation |
| GET | /products | Eligible product catalog |
| GET, POST | /shopping | List/add wishlist products |
| GET, PATCH, DELETE | /shopping/{product_id} | Wishlist detail/edit/remove |
| PATCH | /shopping/{product_id}/status | Pending/purchased state |
| GET | /shopping/providers | Provider and authorization metadata |
| POST | /shopping/recommendations | Eligible product recommendation |
| POST | /shopping/discover | Personalized discovery ideas |
| POST | /shopping/plan | Wardrobe-aware shopping plan |
| GET, POST | /shopping/concepts | List/save concepts |
| PATCH, DELETE | /shopping/concepts/{concept_id} | Edit notes/remove concept |
| GET, POST | /calendar | List/create calendar entries |

Local interactive documentation: [backend Swagger](http://127.0.0.1:8000/docs). In production backend docs are disabled by default.

### AI service endpoints (internal contract)

| Method | Route |
| --- | --- |
| GET | /health |
| POST | /assistant/chat |
| GET | /knowledge/status |
| POST | /knowledge/ingest |
| POST | /recommendations/outfits |
| POST | /shopping/recommend |
| POST | /shopping/discover |
| POST | /shopping/plan |
| POST | /vision/analyze |

Protected routes use `X-AI-Service-Secret`, not the browser JWT. The AI service also includes Prometheus monitoring. Never call protected AI endpoints directly from frontend code.

## Database and migrations

SQLite is the project's relational source of truth. SQLAlchemy defines models and Alembic applies versioned schema changes. The initial 19 application tables are extended by the saved shopping concepts table, for 20 application tables (plus Alembic's version table).

| Revision | Change |
| --- | --- |
| `92a5935b16e0` | Initial 19-table schema |
| `35fafb09b3c0` | Wishlist notes, status and timestamps |
| `a7c4e91f2b80` | Product color and aesthetic tags |
| `b9d2f4e18a10` | Password reset token fields and JWT token version |
| `c4e8a2f19d03` | Merchant identity, availability and price metadata |
| `d2f7c1a904e1` | User-owned saved shopping concepts (latest revision reviewed) |

From backend/, using its installed Python environment:

```bash
python -m alembic upgrade head
python -m alembic current
python -m alembic heads
python -m scripts.seed_reference_data
```

Reference initialization is intended to be idempotent and production-safe. Keep demonstration seed data separate from real data. Do not reset or downgrade a production database to populate a catalog.

See [database ERD](docs/database-erd.md), [schema documentation](docs/database-schema.md) and [migrations](backend/migrations/versions/). Some historical guides describe earlier schema revisions.

## Testing and CI

Run each command from its corresponding service directory using its own Python environment.

| Directory | Commands |
| --- | --- |
| backend | `python -m pip check`, `python -m scripts.verify_all`, `python -m pytest tests -q` |
| backend | `python -m scripts.backup_database --verify-restore-temp` |
| ai-service | `python -m pip check`, `python -m unittest discover -s tests -v` |
| mock-api | `python -m pytest tests -v --tb=short` |
| frontend | `npm ci`, `npm run lint`, `npm run build` |

[GitHub Actions CI](.github/workflows/ci.yml) checks backend/database integrity, migrations and temporary restoration, frontend lint/build, mock API and AI unit suites, and Docker image health. Frontend package.json does not currently define an automated test script.

CI uses isolated databases and mocked AI calls where applicable; passing CI does not by itself guarantee real provider availability, visual correctness on every device or live email delivery.

### Quick health checks

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8002/health
```

For final deployed acceptance, verify sign-in, public password-reset email URL, garment upload, an AI-generated outfit, assistant chat, shopping planning and calendar persistence with a disposable account.

## Deployment

The reported academic demo uses Vercel for the frontend and separate Render Docker web services for backend and AI.

| Component | Root directory | Deployment settings |
| --- | --- | --- |
| AI | ai-service | Dockerfile default command, /health, configure Groq and AI shared secret |
| Backend | backend | Dockerfile default command, /health, database/JWT/AI/CORS/email/image settings |
| Frontend | frontend | npm ci, npm run build, dist, SPA rewrites via vercel.json |

Deploy in order: AI service, backend, frontend. On the deployed backend set:

```dotenv
APP_ENV=production
AI_SERVICE_URL=https://stylesense-ai-service.onrender.com
AI_SERVICE_TIMEOUT_SECONDS=90
FRONTEND_BASE_URL=https://style-sense-seven.vercel.app
CORS_ORIGINS=https://style-sense-seven.vercel.app
```

On the frontend:

```dotenv
VITE_API_BASE_URL=https://stylesense-backend-2uij.onrender.com/api/v1
VITE_ENABLE_DEV_AUTH_MOCK=false
```

Supply all required secrets through service dashboards. Keep reset links pointed at the public frontend (not localhost), and use the exact origin without a trailing slash for CORS.

**Important blueprint distinction:** [render.yaml](render.yaml) describes an alternative Starter-plan deployment with a private AI service, disks and Render static frontend. It is not a free-tier blueprint or an exact representation of the manually deployed Vercel/Render demo. Its backend command overrides the Dockerfile startup seeding; use the default `python -m scripts.start` command or explicitly seed reference data. The blueprint also omits the full Cloudinary/Brevo environment configuration. Review these differences before using it.

## Security and privacy

- Password hashing with bcrypt and authenticated REST operations with JWT Bearer tokens.
- Ownership checks on wardrobe items, outfits, wishlist records, concepts and calendar entries.
- Password recovery uses expiring, hashed, single-use tokens; successful reset increments token version to invalidate earlier sessions.
- Recovery responses avoid disclosing account existence in their message; rate limiting and trusted frontend link construction reduce abuse.
- Shared AI service authentication and image-host restrictions keep provider credentials out of the frontend.
- Authenticated Cloudinary delivery for clothing imagery; optional body analysis is consent-gated.
- Production CORS is restricted to configured origins, with documentation disabled by default on the backend.

These safeguards are not an independent security certification. The demo uses stateless logout (ordinary tokens remain valid until expiry unless invalidated by a password reset), and process-local rate limits and provider timing differences have limitations.

## Known limitations and roadmap

| Current limitation | Potential improvement |
| --- | --- |
| Free Render filesystem may be ephemeral; user records can disappear on restart/redeploy. | Durable managed database or persistent storage, tested backups and recovery. |
| Cold starts, memory limits and Groq quotas can affect AI availability. | Optimize model initialization, observability and retry behavior. |
| Native FAISS was blocked by Windows Application Control on one development machine. | Use the existing Linux container or an approved native runtime; do not bypass security policy. |
| No authorized live Amazon/Myntra/AJIO inventory or price comparison by default. | Enable approved merchant integrations only after obtaining access and complying with terms. |
| AI recommendations can be inaccurate; knowledge corpus is limited. | Expand provenance-reviewed datasets and evaluation cases. |
| No Google SSO or in-app checkout in current scope. | Optional OAuth integration and approved commerce features. |
| Frontend CI currently focuses on lint/build. | Add automated responsive and end-to-end regression tests. |

## Team and contributions

StyleSense is a collaborative academic engineering project. The responsibility split below is a portfolio-friendly summary; complete teammate names and precise ownership before publishing.

| Contributor | Focus area |
| --- | --- |
| [Venkata Naga Sai Rohitha Bollineni](https://github.com/bvnsrohitha08) | Frontend engineering, responsive UI, feature/API integration, deployment coordination |
| _[Sushumna Durga Adapa](https://github.com/Sushumna01) | Backend/API engineering, authentication and business logic |
| _[Joshua Eliazer Chintapalli](https://github.com/JoshuaEliazer) | Database and AI integration, schema, persistence and RAG support |
| _[Jashvir Gummidi](https://github.com/GJashvir19) | AI/ML engineering, model integration and evaluation |

See [team responsibilities](docs/team-responsibilities.md) and [GitHub contribution history](https://github.com/bvnsrohitha08/StyleSense/graphs/contributors). Use actual contribution evidence when assigning individual academic or internship credit.

## Further documentation

- [Architecture](docs/architecture.md) and [AI pipeline](docs/ai-pipeline.md)
- [API contracts](docs/api-contracts.md) and [Postman resources](postman/)
- [Backend README](backend/README.md) and [AI service README](ai-service/README.md)
- [Database setup](docs/database-setup.md), [testing](docs/database-testing.md) and [AI integration](docs/database-ai-integration.md)
- [CI/CD guide](docs/ci-cd-guide.md) and [deployment guide](docs/deployment-guide.md)
- [Privacy policy](docs/privacy-policy.md) and [contributing](CONTRIBUTING.md)

Some linked documentation predates later shopping and recovery features. Prefer the current source code, environment templates and migrations if a historical guide differs.

**Repository reference:** [main at 3715dec](https://github.com/bvnsrohitha08/StyleSense/commit/3715dec4d580131c41f871c363599075f10e41a9), reviewed 9 December 2026. No separate license file was visible at the repository root. Public visibility does not itself grant an open-source license; contact the maintainers before reuse beyond applicable permissions.

---

*StyleSense — make more of your wardrobe, one outfit at a time.*
