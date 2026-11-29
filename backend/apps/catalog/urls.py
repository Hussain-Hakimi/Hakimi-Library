from django.urls import path
from . import views
from . import admin_views

urlpatterns = [
    path("books/", views.book_list, name="book-list"),
    path("books/<slug:slug>/", views.book_detail, name="book-detail"),
    path("categories/", views.category_list, name="category-list"),
    path("admin/dashboard/", admin_views.admin_dashboard, name="admin-dashboard"),
    path("admin/books/", admin_views.admin_books, name="admin-books"),
    path("admin/categories/", admin_views.admin_categories, name="admin-categories"),
    path("admin/users/", admin_views.admin_users, name="admin-users"),
]
