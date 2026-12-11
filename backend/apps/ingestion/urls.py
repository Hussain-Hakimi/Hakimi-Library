from django.urls import path
from . import views

urlpatterns = [
    path("admin/book-upload-sessions/", views.create_book_upload_session, name="create-book-upload-session"),
    path("admin/book-upload-sessions/<int:pk>/", views.get_book_upload_session, name="get-book-upload-session"),
    path("admin/book-upload-sessions/<int:pk>/authorize/", views.authorize_book_session_upload, name="authorize-book-session-upload"),
    path("admin/book-upload-sessions/<int:pk>/verify/", views.verify_book_session_upload, name="verify-book-session-upload"),
    path("admin/book-upload-sessions/<int:pk>/metadata/", views.save_book_upload_metadata, name="save-book-upload-metadata"),
    path("admin/book-upload-sessions/<int:pk>/finalize/", views.finalize_book_upload_session, name="finalize-book-upload-session"),
    path("admin/uploads/authorize/", views.authorize_upload, name="authorize-upload"),
    path("admin/uploads/<int:pk>/verify/", views.verify_upload, name="verify-upload"),
    path("admin/imports/csv/", views.import_csv, name="import-csv"),
    path("admin/imports/items/<int:pk>/book/", views.create_import_book, name="create-import-book"),
    path("admin/rights-review/", views.rights_review, name="rights-review"),
]
