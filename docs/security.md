# Security operations

- Django owns passwords, sessions, authorization, and roles.
- Sensitive unauthenticated actions are rate limited by client IP.
- Browser state-changing requests use Django CSRF protection.
- Production requires HTTPS, secure cookies, HSTS, a secret key, explicit hosts, and explicit CORS origins.
- PDFs are uploaded directly to private object storage with temporary URLs. The server verifies type, size, and PDF signature after upload.
- Reader downloads use five-minute signed URLs only after authentication, rights approval, publication, and verified-file checks.
- Unknown or restricted content remains unpublished.
- Audit events record sensitive administration actions.

Review CORS origins, user roles, R2 credentials, logs, and dependency updates regularly. Rotate credentials promptly if exposure is suspected.
