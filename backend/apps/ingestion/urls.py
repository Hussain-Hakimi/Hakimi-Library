from django.urls import path
from . import views

urlpatterns = [
    path("admin/uploads/authorize/", views.authorize_upload, name="authorize-upload"),
    path("admin/uploads/<int:pk>/verify/", views.verify_upload, name="verify-upload"),
    path("admin/imports/csv/", views.import_csv, name="import-csv"),
    path("admin/imports/items/<int:pk>/book/", views.create_import_book, name="create-import-book"),
    path("admin/rights-review/", views.rights_review, name="rights-review"),
]
