# Hakimi Library | کتابخانه حکیمی

A bilingual (Dari/English) digital-library monorepo. Django is the API, authorization, and administration source of truth; Next.js provides the public site and custom administration experience.

## Current status

The Phase 10 release configuration is complete. GitHub Actions verifies Django migrations/tests and Next.js type, test, and production-build checks on pull requests and `master` pushes. Deploying to production remains dependent on your PostgreSQL, R2, domain, and email-provider configuration.

## Local development

1. Copy `.env.example` to `.env` and replace development values as needed. Django loads this file automatically in development.
2. Backend: create a virtual environment, install `backend/requirements.txt`, then run `python manage.py migrate` and `python manage.py runserver` from `backend/`.
3. Frontend: run `npm install` then `npm run dev` from `frontend/`.

The API health endpoint is available at `GET /api/health/`.

See [docs/architecture.md](docs/architecture.md) for the intended system design, [docs/development.md](docs/development.md) for commands, and [docs/deployment.md](docs/deployment.md) for production release steps.
