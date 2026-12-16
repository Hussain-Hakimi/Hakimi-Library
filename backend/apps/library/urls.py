from django.urls import path
from . import views

urlpatterns = [
    path("library/favorites/", views.favorites, name="favorites"),
    path("library/favorites/<slug:slug>/", views.favorite_detail, name="favorite-detail"),
    path("library/progress/", views.progress, name="progress-list"),
    path("library/progress/<slug:slug>/", views.progress, name="progress-detail"),
    path("library/history/", views.history, name="history"),
    path("library/read/<slug:slug>/", views.start_reading, name="start-reading"),
    path("library/download/<slug:slug>/", views.download_book, name="download-book"),
]
