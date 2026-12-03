# API reference

All endpoints begin with `/api/`. Browser session endpoints require a CSRF token, obtained from `GET /api/csrf/`.

| Area | Endpoints |
| --- | --- |
| Health | `GET /health/` |
| Authentication | `POST /auth/register/`, `/auth/login/`, `/auth/logout/`, `/auth/password/reset/`, `/auth/password/change/`; `GET,PATCH /auth/profile/` |
| Catalog | `GET /books/`, `GET /books/{slug}/`, `GET /categories/` |
| Library | `GET,POST /library/favorites/`, `DELETE /library/favorites/{slug}/`, `GET,PATCH /library/progress/{slug}/`, `GET /library/history/`, `POST /library/read/{slug}/` |
| Community | `GET,POST /books/{slug}/reviews/`, `PATCH,DELETE /reviews/{id}/`, `POST /reviews/{id}/report/` |
| Admin | `/admin/dashboard/`, `/admin/books/`, `/admin/users/`, `/admin/categories/`, `/admin/uploads/authorize/`, `/admin/imports/csv/`, `/admin/rights-review/` |

Catalog listing supports `search`, `category`, `language`, `ordering` (`newest`, `title`, `popular`), `page`, and `page_size`.

Administrative and personal-library endpoints enforce backend session and role permissions. The frontend never grants access by itself.

## Frontend-to-backend mapping

Browser calls use the same-origin `/api` path through the Next.js rewrite. Server-rendered catalog pages call `BACKEND_ORIGIN` directly; this variable is server-only.

| Frontend feature | API endpoint(s) | Django view | Serializer / response | Database models |
| --- | --- | --- | --- | --- |
| Catalog pages and filters | `GET /books/`, `GET /books/{slug}/`, `GET /categories/` | `catalog.views.book_list`, `book_detail`, `category_list` | `BookListSerializer`, `BookDetailSerializer`, `CategorySerializer`; paginated listing | `Book`, `Author`, `Category` |
| CSRF and account access | `GET /csrf/`, `POST /auth/register/`, `/auth/login/`, `/auth/logout/`, `GET,PATCH /auth/profile/`, `POST /auth/password/change/`, `/auth/password/reset/` | `accounts.views.csrf`, `register`, `login_view`, `logout_view`, `profile`, `change_password`, `password_reset` | `RegisterSerializer`, `LoginSerializer`, `UserSerializer`, `PasswordChangeSerializer`; CSRF endpoint returns `csrfToken`; reset uses Django `PasswordResetForm` | `accounts.User` |
| Favorites and reading activity | `GET,POST /library/favorites/`, `GET /library/history/`, `PATCH /library/progress/{slug}/` | `library.views.favorites`, `history`, `progress` | `FavoriteSerializer`, `ReadingHistorySerializer`, `ReadingProgressSerializer`, `ReadingProgressUpdateSerializer` | `Favorite`, `ReadingHistory`, `ReadingProgress`, `Book`, `accounts.User` |
| PDF reader | `POST /library/read/{slug}/`, then `PATCH /library/progress/{slug}/`; browser uploads use the returned signed URL directly | `library.views.start_reading`, `progress`; upload authorization/verification use `ingestion.views.authorize_upload`, `verify_upload` | `ReadingProgressSerializer`, `BookFileSerializer`; read response includes a time-limited `signed_url` when storage is configured | `Book`, `BookFile`, `ReadingHistory`, `ReadingProgress`, `accounts.User` |
| Reviews | `GET,POST /books/{slug}/reviews/` | `community.views.reviews` | `ReviewSerializer`; GET returns `average`, `count`, and `results` | `Review`, `Book`, `accounts.User` |
| Member dashboard | `GET /dashboard/` | `community.views.dashboard` | JSON counts and recent `ReviewSerializer` results | `Favorite`, `ReadingHistory`, `Review`, `accounts.User` |
| Admin dashboard and catalog | `GET /admin/dashboard/`, `GET,PATCH /admin/books/`, `GET,POST /admin/categories/`, `GET,PATCH /admin/users/` | `catalog.admin_views.admin_dashboard`, `admin_books`, `admin_categories`, `admin_users` | `BookListSerializer` and `CategorySerializer`; dashboard/user summaries are JSON responses | `Book`, `Category`, `accounts.User`, `AuditLog` |
| Admin import and rights review | `POST /admin/imports/csv/`, `/admin/imports/items/{id}/book/`, `/admin/uploads/authorize/`, `/admin/uploads/{id}/verify/`, `GET,PATCH /admin/rights-review/` | `ingestion.views.import_csv`, `create_import_book`, `authorize_upload`, `verify_upload`, `rights_review` | `BulkImportSerializer`, `BookFileSerializer`; rights-review view returns JSON | `BulkImport`, `BulkImportItem`, `BookFile`, `Book`, `Author`, `AuditLog` |

The backend also exposes `DELETE /library/favorites/{slug}/`, `GET /library/progress/`, review edit/delete/report, and moderation endpoints that are not currently called by a frontend page. The health path in the first table is `/api/health/`.
