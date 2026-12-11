# API reference

All endpoints begin with `/api/`. Browser session endpoints require a CSRF token, obtained from `GET /api/csrf/`.

| Area | Endpoints |
| --- | --- |
| Health | `GET /health/` |
| Authentication | `POST /auth/register/`, `/auth/login/`, `/auth/google/`, `/auth/google/link/`, `/auth/logout/`, `/auth/password/reset/`, `/auth/password/change/`; `GET,PATCH /auth/profile/` |
| Catalog | `GET /books/`, `GET /books/{slug}/`, `GET /categories/` |
| Articles | `GET /articles/`, `GET /articles/{slug}/`, `GET /article-categories/` |
| Library | `GET,POST /library/favorites/`, `DELETE /library/favorites/{slug}/`, `GET,PATCH /library/progress/{slug}/`, `GET /library/history/`, `POST /library/read/{slug}/` |
| Community | `GET,POST /books/{slug}/reviews/`, `PATCH,DELETE /reviews/{id}/`, `POST /reviews/{id}/report/` |
| Admin | `/admin/dashboard/`, `/admin/books/`, `/admin/users/`, `/admin/categories/`, `/admin/articles/`, `/admin/article-categories/`, `/admin/articles/media/upload/`, `/admin/book-upload-sessions/` (create), `/admin/book-upload-sessions/{id}/` (resume), `/{id}/authorize/`, `/{id}/verify/`, `/{id}/metadata/`, `/{id}/finalize/`, `/admin/uploads/authorize/`, `/admin/imports/csv/`, `/admin/rights-review/` |

Catalog listing supports `search`, `category`, `language`, `ordering` (`newest`, `title`, `popular`), `page`, and `page_size`.

Administrative and personal-library endpoints enforce backend session and role permissions. The frontend never grants access by itself.

## Frontend-to-backend mapping

Browser calls use the same-origin `/api` path through the Next.js rewrite. Server-rendered catalog pages call `BACKEND_ORIGIN` directly; this variable is server-only.

| Frontend feature | API endpoint(s) | Django view | Serializer / response | Database models |
| --- | --- | --- | --- | --- |
| Catalog pages and filters | `GET /books/`, `GET /books/{slug}/`, `GET /categories/` | `catalog.views.book_list`, `book_detail`, `category_list` | `BookListSerializer`, `BookDetailSerializer`, `CategorySerializer`; paginated listing | `Book`, `Author`, `Category` |
| Public articles | `GET /articles/`, `GET /articles/{slug}/`, `GET /article-categories/` | `articles.views.article_list`, `article_detail`, `article_category_list` | `ArticleListSerializer`, `ArticleDetailSerializer`, `ArticleCategorySerializer`; public results include published articles only | `Article`, `ArticleCategory`, `ArticleTag`, `accounts.User` |
| Article editor and publishing | `GET,POST /admin/articles/`, `GET,PATCH,DELETE /admin/articles/{id}/`, `POST /admin/articles/{id}/publish/`, `/unpublish/`, `GET,POST /admin/article-categories/` | `articles.views.admin_article_list_create`, `admin_article_detail`, `admin_article_publish`, `admin_article_unpublish`, `admin_article_category_list` | Paginated article results and article/category serializers; editors can publish only when granted `can_publish_articles` | `Article`, `ArticleCategory`, `ArticleTag`, `AuditLog`, `accounts.User` |
| Article media | `POST /admin/articles/media/upload/`, `POST /admin/articles/media/{public_id}/verify/`, `GET /articles/media/{public_id}/` | `articles.views.admin_article_media_upload`, `admin_article_media_verify`, `article_media` | Signed private upload, server-side size/MIME-signature verification, then private-bucket proxy delivery only for verified images attached to published articles | `ArticleMedia`, `Article`, `AuditLog` |
| CSRF and account access | `GET /csrf/`, `POST /auth/register/`, `/auth/login/`, `/auth/google/`, `/auth/google/link/`, `/auth/logout/`, `GET,PATCH /auth/profile/`, `POST /auth/password/change/`, `/auth/password/reset/` | `accounts.views.csrf`, `register`, `login_view`, `logout_view`, `profile`, `change_password`, `password_reset` | `RegisterSerializer`, `LoginSerializer`, `UserSerializer`, `PasswordChangeSerializer`; CSRF endpoint returns `csrfToken`; reset uses Django `PasswordResetForm` | `accounts.User` |
| Favorites and reading activity | `GET,POST /library/favorites/`, `GET /library/history/`, `PATCH /library/progress/{slug}/` | `library.views.favorites`, `history`, `progress` | `FavoriteSerializer`, `ReadingHistorySerializer`, `ReadingProgressSerializer`, `ReadingProgressUpdateSerializer` | `Favorite`, `ReadingHistory`, `ReadingProgress`, `Book`, `accounts.User` |
| PDF reader | `POST /library/read/{slug}/`, then `PATCH /library/progress/{slug}/`; browser uploads use the returned signed URL directly | `library.views.start_reading`, `progress`; upload authorization/verification use `ingestion.views.authorize_upload`, `verify_upload` | `ReadingProgressSerializer`, `BookFileSerializer`; read response includes a time-limited `signed_url` when storage is configured | `Book`, `BookFile`, `ReadingHistory`, `ReadingProgress`, `accounts.User` |
| Reviews | `GET,POST /books/{slug}/reviews/` | `community.views.reviews` | `ReviewSerializer`; GET returns `average`, `count`, and `results` | `Review`, `Book`, `accounts.User` |
| Member dashboard | `GET /dashboard/` | `community.views.dashboard` | JSON counts and recent `ReviewSerializer` results | `Favorite`, `ReadingHistory`, `Review`, `accounts.User` |
| Admin dashboard and catalog | `GET /admin/dashboard/`, `GET,PATCH /admin/books/`, `GET,POST /admin/categories/`, `GET,PATCH /admin/users/` | `catalog.admin_views.admin_dashboard`, `admin_books`, `admin_categories`, `admin_users` | `BookListSerializer` and `CategorySerializer`; dashboard/user summaries are JSON responses | `Book`, `Category`, `accounts.User`, `AuditLog` |
| PDF-first book publishing | `POST /admin/book-upload-sessions/`, `GET /admin/book-upload-sessions/{id}/`, `POST /{id}/authorize/`, `/ {id}/verify/`, `PATCH /{id}/metadata/`, `POST /{id}/finalize/` | `ingestion.views.create_book_upload_session`, `get_book_upload_session`, `authorize_book_session_upload`, `verify_book_session_upload`, `save_book_upload_metadata`, `finalize_book_upload_session` | Owner-scoped upload-session JSON; direct signed Tigris upload; PDF signature/size/SHA-256 verification; atomic Book + BookFile creation | `BookUploadSession`, `BookFile`, `Book`, `Author`, `Category`, `AuditLog` |
| Admin import and rights review | `POST /admin/imports/csv/`, `/admin/imports/items/{id}/book/`, `/admin/uploads/authorize/`, `/admin/uploads/{id}/verify/`, `GET,PATCH /admin/rights-review/` | `ingestion.views.import_csv`, `create_import_book`, `authorize_upload`, `verify_upload`, `rights_review` | `BulkImportSerializer`, `BookFileSerializer`; rights-review view returns JSON | `BulkImport`, `BulkImportItem`, `BookFile`, `Book`, `Author`, `AuditLog` |

The backend also exposes `DELETE /library/favorites/{slug}/`, `GET /library/progress/`, review edit/delete/report, and moderation endpoints that are not currently called by a frontend page. The health path in the first table is `/api/health/`.
