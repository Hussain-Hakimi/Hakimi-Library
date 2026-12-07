from django.urls import path
from . import views


urlpatterns = [
    path("articles/", views.article_list, name="article-list"),
    path("articles/<slug:slug>/", views.article_detail, name="article-detail"),
    path("article-categories/", views.article_category_list, name="article-category-list"),
    path("articles/media/<uuid:public_id>/", views.article_media, name="article-media"),
    path("admin/articles/", views.admin_article_list_create, name="admin-article-list"),
    path("admin/articles/<int:pk>/", views.admin_article_detail, name="admin-article-detail"),
    path("admin/articles/<int:pk>/publish/", views.admin_article_publish, name="admin-article-publish"),
    path("admin/articles/<int:pk>/unpublish/", views.admin_article_unpublish, name="admin-article-unpublish"),
    path("admin/articles/media/upload/", views.admin_article_media_upload, name="admin-article-media-upload"),
    path("admin/articles/media/<uuid:public_id>/verify/", views.admin_article_media_verify, name="admin-article-media-verify"),
    path("admin/article-categories/", views.admin_article_category_list, name="admin-article-category-list"),
]
