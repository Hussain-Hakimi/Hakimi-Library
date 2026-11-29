# Architecture

Hakimi Library is a single repository containing two deployable applications:

- `frontend/`: Next.js App Router application, TypeScript, Tailwind CSS, and accessible responsive UI.
- `backend/`: Django and Django REST Framework API. It owns accounts, roles, catalog data, rights decisions, audit data, and authorization.

The browser will use same-site cookie authentication in production. CSRF protection remains enabled, and the frontend never decides whether a user may access data or files. Private book assets will ultimately reside in object storage; Django issues narrowly scoped, time-limited access only for rights-approved content.

## Planned bounded contexts

- `accounts`: users, profiles, role assignments, suspension.
- `catalog`: books, authors, categories, file metadata and rights workflow.
- `library`: favorites, reading history, and progress.
- `community`: reviews, reports, moderation.
- `audit`: sensitive administrative events.

## Local database

SQLite is used only as the initial development fallback. Production will use PostgreSQL, configured by `DATABASE_URL`; migrations remain the schema source of truth.
