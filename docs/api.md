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
