# Hakimi Library | کتابخانه حکیمی

A bilingual (Dari/English) digital-library monorepo. Django is the API, authorization, and administration source of truth; Next.js provides the public site and custom administration experience.

## Current status

The application is prepared for a Vercel frontend and Railway Django API. GitHub Actions checks Django migrations/tests and production settings, frontend lint/type/tests/build, and dependency advisories on pull requests and `master` pushes. No production deployment or hosted database is configured by this repository; deployment still requires your PostgreSQL, domain, and transactional email settings. Private PDF storage remains an optional later integration.

## Local development

1. Copy `.env.example` to `.env` and replace development values as needed. Django loads this file automatically in development.
2. Backend: create a virtual environment, install `backend/requirements.txt`, then run `python manage.py migrate` and `python manage.py runserver` from `backend/`.
3. Frontend: run `npm install` then `npm run dev` from `frontend/`.

The API health endpoint is available at `GET /api/health/`.

See [docs/architecture.md](docs/architecture.md) for the application map, [docs/api.md](docs/api.md) for frontend-to-backend endpoint mappings, [docs/development.md](docs/development.md) for local commands, and [docs/deployment.md](docs/deployment.md) for Vercel/Railway setup and troubleshooting.
