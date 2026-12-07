from django.urls import path
from . import views


urlpatterns = [
    path("articles/", views.article_list, name="article-list"),
    path("articles/<slug:slug>/", views.article_detail, name="article-detail"),
    path("article-categories/", views.article_category_list, name="article-category-list"),
    path("admin/articles/", views.admin_article_list_create, name="admin-article-list"),
    path("admin/articles/<int:pk>/", views.admin_article_detail, name="admin-article-detail"),
    path("admin/articles/<int:pk>/publish/", views.admin_article_publish, name="admin-article-publish"),
    path("admin/articles/<int:pk>/unpublish/", views.admin_article_unpublish, name="admin-article-unpublish"),
    path("admin/articles/media/upload/", views.admin_article_media_upload, name="admin-article-media-upload"),
]
