# Production deployment

The supported production layout is a Next.js frontend on Vercel and a Django API on Railway. PostgreSQL must be provisioned separately or attached to the Railway project; this repository does not create a hosted database. Do not configure production credentials in committed files.

## Required environment variables

| Variable | Service | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Railway | Unique, randomly generated Django signing key (at least 50 characters). |
| `DJANGO_DEBUG` | Railway | Set to `False`. |
| `DJANGO_ALLOWED_HOSTS` | Railway | Comma-separated backend hostnames, without scheme or path. |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Railway | Exact HTTPS frontend origins, comma-separated. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Railway | Exact HTTPS frontend origins allowed to make cookie-authenticated unsafe requests. |
| `DATABASE_URL` | Railway | PostgreSQL URL; reference the Railway PostgreSQL service's `DATABASE_URL`. |
| `DJANGO_EMAIL_BACKEND` | Railway | Explicit non-console backend. For SMTP use `django.core.mail.backends.smtp.EmailBackend`. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Railway | Transactional email provider settings when using SMTP. Keep credentials in Railway variables. |
| `EMAIL_USE_TLS`, `EMAIL_USE_SSL`, `DEFAULT_FROM_EMAIL` | Railway | SMTP transport and sender settings. Configure TLS or SSL according to the provider, not both. |
| `BACKEND_ORIGIN` | Vercel | Railway backend HTTPS origin, with no path. Server-only; never prefix it with `NEXT_PUBLIC_`. |
| `NEXT_PUBLIC_SITE_URL` | Vercel | Canonical public frontend HTTPS URL. |
| `PORT` | Railway | Injected by Railway. The backend Docker command binds to it; do not hardcode a production port. |
| `OBJECT_STORAGE_*` | Railway, later | Optional private object-storage credentials and bucket settings. Not required for the API to start; upload and signed-reader features need storage configuration. |

`DJANGO_LOG_LEVEL` is optional and defaults to `INFO`. `POSTGRES_PASSWORD` in the environment example is only for the self-managed Compose stack; Railway should use its PostgreSQL variable reference instead.

## Deploy the backend to Railway

1. Connect the existing GitHub repository to a Railway project and create a backend service. Reuse an existing PostgreSQL service if one is already provisioned; otherwise create one deliberately.
2. Set the backend service **Root Directory** to `/backend`. This is the monorepo service root, not a watch path or build command. Railway will find `backend/Dockerfile` there; no `railway.toml` is required. Do not set a separate build or start command unless intentionally overriding the Dockerfile.
3. Configure the variables listed above. Set `DATABASE_URL` to a Railway variable reference for the PostgreSQL service (for example, `${{Postgres.DATABASE_URL}}`, using the actual service name). Set `DJANGO_ALLOWED_HOSTS` to the backend's Railway hostname; the app also explicitly allows Railway's health-check host, `healthcheck.railway.app`. Set both browser-origin variables to the Vercel frontend origin.
4. Configure Railway's health check path as `/api/health/`. This endpoint is exempt from Django's HTTPS redirect so Railway's internal HTTP probe can receive a 200 response; HTTPS redirects remain enabled for all other paths. The service binds to Railway's injected `PORT`; Gunicorn logs to stdout/stderr for Railway log collection.
5. Deploy the backend. After PostgreSQL and the runtime variables are available, run `python manage.py migrate` once from the deployed backend service shell. The current cache uses process-local memory, so Django does not need a `django_cache` database table; if you deliberately switch to Django's database cache backend later, create its cache table as part of that change. Migrations are intentionally not run automatically during startup, avoiding concurrent startup migration races. Run `python manage.py check --deploy` in the same configured environment.
6. Create the initial administrator with `python manage.py createsuperuser`, then assign only the required library role.

The Docker image collects Django static assets during its build and serves them through WhiteNoise. The startup command is compatible with `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`; the container shell command uses `PORT` with a local default for Docker Compose.

## Deploy the frontend to Vercel

1. Import the repository into Vercel and set the frontend **Root Directory** to `frontend`.
2. Set `BACKEND_ORIGIN` to the Railway backend HTTPS origin and `NEXT_PUBLIC_SITE_URL` to the Vercel site URL. Configure both for the production environment and rebuild after changing them because the API rewrite target is selected at build time.
3. Keep `BACKEND_ORIGIN` server-only. Browser code uses same-origin `/api/*` requests through the Next.js rewrite; Django remains the authority for authentication and authorization.
4. Confirm the Vercel origin matches Railway's `DJANGO_CORS_ALLOWED_ORIGINS` and `DJANGO_CSRF_TRUSTED_ORIGINS`, then check the frontend's catalog, login/logout, account, and admin flows.

## PostgreSQL and migration safety

Use the PostgreSQL service URL in `DATABASE_URL`; production settings reject missing or non-PostgreSQL database URLs. The Django database configuration enables persistent connections and connection health checks. SQLite remains a local-development fallback only. Back up PostgreSQL and verify a restore procedure before applying migrations; never reset or replace an existing database as part of deployment.

## Optional self-managed Docker Compose

The Compose file starts one PostgreSQL service, the Django API, and the Next.js app. Provide `.env.production` securely and set a URL-safe `POSTGRES_PASSWORD` (for example, a generated hex value) for the Compose PostgreSQL connection. Run:

```sh
docker compose --env-file .env.production -f docker-compose.production.yml up -d --build
```

Compose waits for PostgreSQL readiness and passes `BACKEND_ORIGIN=http://backend:8000` into the frontend build and runtime. The frontend and backend bind only to host loopback ports 3000 and 8000 for a host-based reverse proxy. This setup is separate from Railway and does not include TLS termination; put it behind a maintained HTTPS reverse proxy.

## Storage, health checks, and troubleshooting

Object storage is not required for deploying the API. Configure the `OBJECT_STORAGE_*` variables only after the external private bucket is provisioned. Until then, PDF upload authorization and signed reading return an unavailable/not-configured response; no local PDF directory is used as a production fallback.

Verify `GET https://<backend-host>/api/health/` returns HTTP 200. If Railway reports the service unhealthy, check that the health path includes `/api/`, the container binds to the injected `PORT`, and startup logs show Gunicorn listening. A startup configuration error names the missing environment variable; do not work around it by enabling `DEBUG`. For CSRF/CORS failures, check exact HTTPS origins and rebuild the frontend if `BACKEND_ORIGIN` changed. For password-reset delivery failures, verify the SMTP host, credentials, sender, and TLS mode. For catalog or reader failures, inspect backend logs and confirm database/storage variables are configured.

Do not treat deployment as verified until the production health check, authenticated flows, catalog, admin permissions, and any configured storage workflows have been tested against the actual services.
