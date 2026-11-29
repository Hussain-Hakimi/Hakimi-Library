# Database and backup guide

PostgreSQL is the production database. Schema changes are maintained exclusively through Django migrations.

Core relationships:

- A book has authors, categories, rights metadata, and at most one private `BookFile`.
- A user has favorites, reading progress/history, reviews, reports, and audit events.
- A review is unique per user/book.
- A favorite and reading-progress record are unique per user/book.
- Each bulk-import item belongs to a batch and records validation state.

Back up PostgreSQL daily and retain backups according to your policy. Regularly test restoring into an isolated environment. R2 is not a database backup: enable bucket versioning or an equivalent retention policy and document recovery steps separately.
