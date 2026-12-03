# Security operations

- Django owns passwords, sessions, authorization, and roles.
- Login, registration, and password reset are rate limited by client IP. Production uses Django's PostgreSQL-backed cache so these limits are shared across Gunicorn workers and replicas; initialize its table with `python manage.py createcachetable`.
- Browser state-changing requests use Django CSRF protection.
- Production requires HTTPS, secure cookies, HSTS, a secret key, explicit hosts, and explicit CORS origins.
- Production must use a configured non-console email backend so password-reset tokens are never written to application logs.
- PDFs are uploaded directly to private object storage with temporary URLs. The server verifies type, size, and PDF signature after upload.
- Reader downloads use five-minute signed URLs only after authentication, rights approval, publication, and verified-file checks.
- Unknown or restricted content remains unpublished.
- Audit events record sensitive administration actions.

Object storage is optional at application startup and must be configured separately before upload or signed-reader workflows can be used. Review CORS origins, user roles, storage credentials, logs, and dependency updates regularly. Rotate credentials promptly if exposure is suspected.
