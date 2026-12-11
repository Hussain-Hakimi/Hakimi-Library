# Architecture

Hakimi Library is a monorepo containing two deployable applications:

- `frontend/`: Next.js App Router application, TypeScript, Tailwind CSS, and accessible responsive UI. It is hosted on Vercel.
- `backend/`: Django and Django REST Framework API. It owns accounts, roles, catalog data, rights decisions, audit data, and authorization. It is prepared for Railway.

The browser uses same-origin API requests through a Next.js rewrite to the server-only `BACKEND_ORIGIN`; Django session cookies and CSRF protection remain enabled. The frontend never decides whether a user may access data or files. Private book assets use the existing optional object-storage integration; the API does not require that service to start.

## Bounded contexts

- `accounts`: custom `User` based on Django `AbstractUser`, profiles, roles, suspension, session authentication, CSRF, and password reset.
- `catalog`: `Book`, `Author`, and `Category`; publication and rights approval; public catalog and administrative management.
- `library`: `Favorite`, `ReadingHistory`, and `ReadingProgress`; each is scoped to an authenticated user.
- `community`: `Review` and `Report`; moderated reviews and member activity dashboard.
- `ingestion`: `BookFile`, `BookUploadSession`, `BulkImport`, and `BulkImportItem`; administrator-owned PDF-first staging and verification, atomic book finalization, privileged CSV intake, and rights review. Expired, unfinalized staging objects are removed only by the dry-run-by-default `cleanup_book_upload_sessions --apply` command.
- `audit`: `AuditLog` rows for sensitive administrative actions.

## Frontend surfaces

- Public catalog and detail pages: `/`, `/books`, `/books/[slug]`, `/categories`, `/about`, `/contact`, `/privacy`, and `/terms`.
- Account pages: `/login`, `/register`, `/password-reset`, and `/account`.
- Member pages: `/library`, `/dashboard`, and `/read/[slug]`.
- Staff pages: `/admin` and `/admin/uploads`.
- Shared components provide the bilingual site shell, public-page content, authentication forms, catalog cards, reviews, library actions, and the private PDF reader.

## API feature mapping

The frontend endpoint, Django view, serializer, and model mapping is maintained in [api.md](api.md).

## Database

SQLite is the local development fallback. Production uses PostgreSQL configured through `DATABASE_URL`; Django migrations remain the schema source of truth. The Railway service uses the repository's `backend/` directory and Dockerfile.
