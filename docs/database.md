# Database and backup guide

PostgreSQL is the production database. `psycopg` provides the PostgreSQL driver, `DATABASE_URL` configures the connection, and Django migrations are the schema source of truth. SQLite is retained only as a local-development fallback. Production settings fail if the database URL is missing or does not use PostgreSQL.

## Models and relationships

- `accounts.User` extends Django's user model and has a role and suspension state.
- `catalog.Book` has many-to-many relations to `Author` and `Category`, rights-review metadata, and at most one private `ingestion.BookFile`.
- `library.Favorite`, `ReadingProgress`, and `ReadingHistory` each link one user and one book. Database constraints make each user/book pair unique.
- `community.Review` links one user and one book and is unique per pair. `Report` links a reporter to a review.
- `ingestion.BulkImport` records its creator; each `BulkImportItem` belongs to a batch, has a unique batch/row number, and may reference a created book.
- `audit.AuditLog` records an optional actor (`SET_NULL`) and JSON details for administrative actions.

Book listing indexes cover publication/rights/date and language/title; account role/activity, file upload status/date, and review status also have supporting indexes. Model changes must be reviewed against existing data and implemented through additive, reversible migrations where possible. Do not reset a production database or edit migration history.

Production's shared Django cache uses the same PostgreSQL database in the `django_cache` table so API throttles and catalog caching work across application workers. Create that framework-managed table once with `python manage.py createcachetable`; it is separate from application model migrations.

Back up PostgreSQL daily and retain backups according to your policy. Regularly test restoring into an isolated environment. Object storage is not a database backup; enable bucket versioning or an equivalent retention policy when that optional service is configured.
