# Contributing to StyleSense

Thank you for your interest in contributing to StyleSense, a Generative AI-powered personalized fashion recommendation and digital wardrobe platform.

This document outlines the development workflow, coding standards, contribution guidelines, and security practices followed by the StyleSense team.

## 1. Ways to Contribute

Contributions are welcome in the following areas:

- Frontend development and UI/UX improvements
- Backend development and API integration
- Database design and optimization
- Generative AI and multimodal inference
- Retrieval-Augmented Generation (RAG)
- Fashion recommendation algorithms
- Security and performance improvements
- Testing and bug fixes
- Documentation and accessibility
- Deployment and DevOps

## 2. Development Team Responsibilities

| Module | Responsibilities |
|---|---|
| Frontend | React components, responsive design, user experience and API integration |
| Backend | FastAPI endpoints, authentication, business logic and service integration |
| Database | SQLite schema, Alembic migrations, data integrity and persistence |
| AI/ML | Groq integration, multimodal analysis, embeddings, FAISS and RAG |
| DevOps | CI/CD, Docker, environment configuration and cloud deployment |

Contributors should coordinate with the relevant module owner before making significant architectural changes.

## 3. Getting Started

### Prerequisites

- Git
- Node.js 24
- Python compatible with the repository requirements
- npm and pip
- Docker (optional, recommended for Linux-based AI service execution)
- VS Code or another suitable code editor

### Clone the Repository

```bash
git clone https://github.com/bvnsrohitha08/StyleSense.git
cd StyleSense
```

Refer to the main [README.md](README.md) for detailed installation, environment configuration, database initialization and service startup instructions.

### Local Development Services

| Service | Default Address |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://127.0.0.1:8000 |
| Backend API | http://127.0.0.1:8000/api/v1 |
| Mock API | http://127.0.0.1:8001 |
| AI Service | http://127.0.0.1:8002 |

The mock API is intended for development and testing only.

## 4. Git Branching Strategy

The `main` branch represents the integrated project and should remain stable.

All functional changes should be developed in separate branches and submitted through pull requests.

### Branch Naming Conventions

| Branch | Purpose |
|---|---|
| `main` | Stable integrated code |
| `feature/<name>` | New functionality |
| `fix/<name>` | Bug fixes |
| `docs/<name>` | Documentation |
| `refactor/<name>` | Code restructuring |
| `test/<name>` | Testing improvements |
| `chore/<name>` | Maintenance and configuration |

Examples:

```text
feature/wardrobe-filters
feature/ai-recommendations
fix/mobile-navigation
fix/password-recovery
docs/update-api-guide
test/shopping-planner
```

### Create a Development Branch

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/your-feature-name
```

Avoid making unreviewed functional changes directly to `main`.

## 5. Coding Standards

### Frontend

- Use reusable React components and functional hooks.
- Follow the existing project directory structure.
- Maintain the established StyleSense design system.
- Preserve responsive layouts across desktop, laptop, tablet and mobile devices.
- Provide appropriate loading, empty, error and success states.
- Use the shared API client instead of duplicating network logic.
- Avoid hardcoded API URLs, credentials and mock production data.
- Maintain semantic HTML and accessible interactive controls.
- Resolve ESLint errors before submitting changes.

### Backend

- Follow the existing modular FastAPI architecture.
- Maintain separation between routes, controllers, services, repositories and validation.
- Use Pydantic schemas for request and response validation.
- Enforce authentication and resource ownership.
- Return appropriate HTTP status codes.
- Handle errors without exposing sensitive internal information.
- Preserve existing API contracts unless coordinated with dependent modules.
- Add regression tests for modified functionality.

### Database

- Use SQLAlchemy models and Alembic migrations.
- Never modify production database schemas manually.
- Maintain foreign keys, unique constraints and data integrity.
- Preserve existing user records during migrations.
- Avoid committing SQLite database files.
- Verify migrations using an isolated development or test database.
- Ensure reference-data seeding remains idempotent.

### AI and RAG

- Keep AI inference separate from backend persistence.
- Use the configured Groq models and embedding pipeline.
- Validate generated responses before returning them to users.
- Ground recommendations in relevant user preferences, wardrobe context and retrieved fashion knowledge.
- Preserve knowledge-source attribution and provenance.
- Do not fabricate product prices, inventory, product URLs or source references.
- Validate AI-generated wardrobe item and product identifiers.
- Clearly distinguish AI-generated results from rule-based fallback results.
- Avoid unnecessary LLM requests and repeated embedding operations.
- Never include sensitive credentials in prompts or logs.

## 6. UI/UX Design Guidelines

StyleSense follows a clean, Pinterest-inspired visual identity.

| Design Element | Standard |
|---|---|
| Primary palette | Sage green and ivory |
| Theme | Light |
| Heading typography | DM Serif Display |
| Body typography | DM Sans |
| Navigation | Responsive top navigation |
| Visual style | Minimal, elegant and fashion-focused |

Maintain visual consistency with existing components.

Desktop and laptop layouts should remain consistent, while tablet and mobile layouts should adapt appropriately.

## 7. API Integration Guidelines

The backend API uses the `/api/v1` prefix.

Protected backend endpoints require JWT authentication.

```http
Authorization: Bearer <access_token>
```

Protected standalone AI service endpoints require the internal service secret.

```http
X-AI-Service-Secret: <internal_service_secret>
```

The frontend must communicate with the backend rather than exposing internal AI service credentials to the browser.

When modifying APIs:

1. Review the existing request and response schemas.
2. Coordinate changes with dependent modules.
3. Update relevant frontend API integrations.
4. Add validation and regression tests.
5. Update documentation where necessary.

## 8. Environment Variables and Security

Use the `.env.example` files as configuration templates.

Never commit:

- `.env` files containing actual credentials
- Groq API keys
- JWT signing secrets
- AI service secrets
- Cloudinary credentials
- Brevo API keys
- Password reset tokens
- Private user information
- Local database files

Additional requirements:

- Enforce user-level data isolation.
- Validate uploaded images and external URLs.
- Use HTTPS in deployed environments.
- Restrict production CORS origins.
- Use the deployed frontend origin for password recovery links.
- Do not log passwords, authentication tokens or private wardrobe data.
- Do not disable security checks to bypass development issues.

If a credential is accidentally exposed, notify the maintainers and rotate it immediately.

Report security vulnerabilities privately to the repository maintainers rather than publishing sensitive details in a public issue.

## 9. Shopping and External Merchant Guidelines

StyleSense supports personalized shopping concepts, wardrobe gap analysis, budget allocation and external store discovery.

Contributors must:

- Use approved merchant domains for external search links.
- Respect merchant terms of service and data usage permissions.
- Avoid unauthorized scraping or bypassing access restrictions.
- Enable product-feed providers only after appropriate authorization.
- Distinguish suggested spending allocations from actual product prices.
- Avoid presenting unverified products as live inventory.
- Preserve saved shopping concepts and wishlist ownership.
- Keep development-only catalog data out of production responses.

## 10. Testing and Verification

Run tests relevant to the module being changed before submitting a pull request.

### Frontend

From the `frontend` directory:

```bash
npm ci
npm run lint
npm run build
```

### Backend

From the `backend` directory, using its configured Python environment:

```bash
python -m pip check
python -m alembic heads
python -m pytest tests/ -q
```

For consolidated verification:

```bash
python -m scripts.verify_all
```

Use an isolated test database for verification.

### AI Service

From the `ai-service` directory:

```bash
python -m pip check
python -m unittest discover -s tests -v
```

Use mocked provider responses for routine automated tests wherever appropriate.

### Mock API

From the `mock-api` directory:

```bash
python -m pytest tests/ -v --tb=short
```

### Testing Expectations

- Test the functionality affected by the change.
- Verify authentication and ownership when relevant.
- Check failure and fallback behavior.
- Test responsive layouts when UI changes affect them.
- Avoid unnecessary repeated browser sessions or expensive live AI requests.
- Run broader integration verification before major releases.
- Ensure relevant GitHub Actions checks pass before merging.

## 11. Commit Message Guidelines

Use clear, descriptive Conventional Commit-style messages.

Format:

```text
type(scope): short description
```

| Type | Meaning |
|---|---|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation |
| `refactor` | Code restructuring |
| `test` | Tests |
| `style` | Formatting or non-functional style changes |
| `perf` | Performance improvement |
| `chore` | Maintenance |
| `ci` | CI/CD changes |

Examples:

```text
feat(frontend): add personalized shopping planner
feat(ai): integrate wardrobe-aware recommendations
fix(auth): enforce production password reset origin
fix(closet): resolve image preview issue
test(backend): verify user data isolation
docs: update deployment instructions
```

Keep commits focused on related changes.

## 12. Submitting Changes

Review the modified files:

```bash
git status
git diff
git diff --check
```

Stage only the intended files:

```bash
git add <modified-files>
git commit -m "feat(scope): describe your changes"
git push -u origin feature/your-feature-name
```

Open a pull request targeting `main`.

## 13. Pull Request Guidelines

Every pull request should contain the following information:

### Summary

Describe the purpose of the change.

### Changes Implemented

Explain the major functionality added, modified or removed.

### Affected Modules

Identify the affected frontend, backend, database, AI or deployment components.

### Testing Performed

Provide the tests executed and their actual results.

### Screenshots

Include screenshots when they materially help reviewers understand visual changes.

### Configuration and Migration Changes

Mention new environment variables, database migrations or deployment requirements.

### Known Limitations

Document unresolved issues, assumptions and incomplete verification.

### Pull Request Checklist

- [ ] Changes are limited to the intended scope.
- [ ] Existing functionality is preserved.
- [ ] Relevant tests pass.
- [ ] Frontend lint and build pass when applicable.
- [ ] API contracts remain compatible or changes are documented.
- [ ] Database migrations are included when required.
- [ ] Authentication and ownership checks are preserved.
- [ ] No credentials or private data are committed.
- [ ] Documentation is updated where necessary.
- [ ] Relevant CI checks pass.
- [ ] Known limitations are disclosed.

## 14. Reporting Bugs

Create an issue through the [GitHub Issues page](https://github.com/bvnsrohitha08/StyleSense/issues).

Include:

- A descriptive title
- Affected module
- Steps to reproduce
- Expected behavior
- Actual behavior
- Operating system and browser, if relevant
- Sanitized error logs
- Screenshots, if helpful

Remove personal information, passwords, API keys and authentication tokens before attaching logs or screenshots.

## 15. Suggesting Features

Feature requests should explain:

- The problem being addressed
- The proposed solution
- Expected user benefits
- Affected modules
- Potential technical dependencies
- Security, performance and deployment considerations

Major architectural changes should be discussed with the team before implementation.

## 16. Deployment Guidelines

StyleSense uses Vercel for the frontend and Render for backend and AI service hosting.

Cloudinary provides image storage, while Brevo supports password recovery emails.

Before deploying:

- Confirm that relevant CI checks pass.
- Verify production environment variables.
- Ensure the AI service and backend use matching internal secrets.
- Confirm the frontend API base URL and backend CORS configuration.
- Verify database migration compatibility.
- Back up important data before changes that may replace storage.
- Review the deployment limitations documented in the README.

The current free-tier deployment may use ephemeral SQLite storage. Service restarts or redeployments can therefore result in database loss.

Do not introduce paid infrastructure or external services without team approval.

## 17. Code Review and Collaboration

All contributors are expected to:

- Communicate respectfully.
- Provide constructive feedback.
- Respect existing architectural decisions.
- Coordinate cross-module changes.
- Avoid overwriting teammates' working code.
- Resolve merge conflicts carefully.
- Document important technical decisions.
- Report limitations and incomplete testing accurately.

Never force-push to shared branches without explicit team agreement.

## 18. Academic Integrity and Third-Party Resources

StyleSense is developed as an academic engineering project.

Contributors must:

- Acknowledge external libraries, datasets and research sources.
- Respect third-party licenses and intellectual property.
- Maintain accurate attribution for fashion knowledge resources.
- Review and understand AI-assisted code before submission.
- Avoid presenting unverified results as completed work.

## 19. Project Resources

- [GitHub Repository](https://github.com/bvnsrohitha08/StyleSense)
- [Project README](README.md)
- [Project Documentation](docs/)
- [GitHub Issues](https://github.com/bvnsrohitha08/StyleSense/issues)
- [Pull Requests](https://github.com/bvnsrohitha08/StyleSense/pulls)
- [GitHub Actions](https://github.com/bvnsrohitha08/StyleSense/actions)
- [Live Application](https://style-sense-seven.vercel.app)

---

Thank you for contributing to StyleSense.

Together, we aim to make personalized fashion more intelligent, accessible and meaningful.

**StyleSense — Your Wardrobe. Your Style. Your AI Stylist.**
