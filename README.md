# Hakimi Library | کتابخانه حکیمی

A bilingual (Dari/English) digital-library monorepo. Django is the API, authorization, and administration source of truth; Next.js provides the public site and custom administration experience.

## Current status

Phase 1 foundation is being established locally. The repository is intentionally not connected to GitHub yet.

## Local development

1. Copy `.env.example` to `.env` and replace development values as needed.
2. Backend: create a virtual environment, install `backend/requirements.txt`, then run `python manage.py migrate` and `python manage.py runserver` from `backend/`.
3. Frontend: run `npm install` then `npm run dev` from `frontend/`.

The API health endpoint is available at `GET /api/health/`.

See [docs/architecture.md](docs/architecture.md) for the intended system design and [docs/development.md](docs/development.md) for commands and conventions.
