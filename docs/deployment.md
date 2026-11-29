# Deployment guide

## Prerequisites

- PostgreSQL 16+ database with TLS enabled.
- Private Cloudflare R2 bucket; do not expose it publicly.
- Separate frontend and API HTTPS domains.
- A transactional email provider configured through Django’s email settings.

## Production environment

Copy `.env.production.example` to a secure secret manager or server-only `.env.production`. Set real values for all variables. In particular, `DJANGO_DEBUG` must be `False`, the secret key must be unique, and allowed hosts/CORS origins must be exact HTTPS origins.

Never provide R2 credentials to the frontend. Only the Django service receives them.

## Release procedure

1. Back up PostgreSQL and verify that the backup can be restored.
2. Deploy the backend image, then run `python manage.py migrate` exactly once.
3. Run `python manage.py check --deploy` with production environment values.
4. Deploy the frontend with its public API and site URLs set at build time.
5. Create a superuser with `python manage.py createsuperuser` and assign the appropriate Hakimi Library role.
6. Verify health at `/api/health/`, login, catalog search, and an approved book’s signed-reader flow.
7. Monitor logs, storage errors, and database health after release.

`docker-compose.production.yml` is a starting point for a self-managed deployment. It does not include TLS termination; place the applications behind a maintained HTTPS reverse proxy or managed platform.

## Rollback

Keep the previous application image available. Roll back application code first; database migrations must be backward-compatible before deployment. Restore PostgreSQL only if a tested rollback plan requires it.
