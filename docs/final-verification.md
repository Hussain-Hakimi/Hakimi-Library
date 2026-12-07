# Local verification

The checks below were run against the current production-readiness changes. They validate the application and container builds locally; they do not represent a Railway, Vercel, or live PostgreSQL deployment.

| Check | Result |
| --- | --- |
| Django tests | Passed: 28 tests |
| Django migration consistency | Passed: `makemigrations --check --dry-run` reported no changes |
| Django production settings | Passed: `check --deploy` with synthetic PostgreSQL, HTTPS-origin, and SMTP settings |
| Disposable PostgreSQL smoke test | Passed: applied Django migrations and served the health endpoint through Gunicorn |
| Backend container | Passed: Docker image built; static collection copied 163 files and post-processed 469 |
| Frontend lint | Passed with 0 errors and 2 existing `<img>` optimization warnings |
| Frontend TypeScript | Passed: `npm run typecheck` |
| Frontend unit tests | Passed: 4 test files, 10 tests |
| Frontend dependency audit | Passed: `npm audit --audit-level=moderate` reported 0 vulnerabilities |
| Frontend production build | Passed: `npm run build`; the unavailable example API origin logged a catalog-fetch fallback during static generation |
| Frontend container | Passed: Docker image built with safe example origins |

No model migrations were generated, and no production database, account, storage bucket, or deployment was accessed or changed. The PostgreSQL smoke test used a disposable local container and ephemeral storage.

## Requires external configuration and verification

- Provision or attach the intended PostgreSQL service and set Railway variables as documented in [deployment.md](deployment.md).
- Configure a real SMTP provider and verify password-reset delivery.
- Configure private object storage before enabling PDF upload or signed reading workflows.
- Run migrations against the intended database, then verify the Railway health check and authenticated frontend/API flows. The current in-process cache does not require `createcachetable`.
- Configure Vercel's backend and site origins, deploy only when authorized, and run production smoke tests.
