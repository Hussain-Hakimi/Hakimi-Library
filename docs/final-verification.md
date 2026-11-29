# v1.0 final verification

Verified locally on 29 November 2026:

| Check | Result |
| --- | --- |
| Frontend TypeScript | Passed: `npm run typecheck` |
| Frontend unit tests | Passed: 2 test files, 2 tests |
| Frontend production build | Passed: `npm run build` |
| Backend Python syntax compilation | Passed: `python -m compileall` |
| Git whitespace check | Passed |
| Working tree at release commit | Clean |

## Not verified locally

- Django migration checks and Django test suite: blocked by the computer's damaged Python `pip`/`ensurepip` installation, which cannot create a dependency-capable virtual environment.
- PostgreSQL integration, R2 upload/download, transactional email, and deployed HTTPS smoke tests: require real production services and credentials.

GitHub Actions is configured to run the Django migration/test checks on a clean Python 3.12 runner once this branch is pushed. Do not call the deployment production-ready until the CI workflow and the production environment smoke test both pass.
