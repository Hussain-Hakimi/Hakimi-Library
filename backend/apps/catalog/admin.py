from django.contrib import admin
from .models import Author, Book, Category

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display=("title","language","is_published","rights_status","rights_review_status","updated_at")
    list_filter=("is_published","language","rights_status","rights_review_status")
    search_fields=("title","authors__name","slug")
    prepopulated_fields={"slug":("title",)}
    filter_horizontal=("authors","categories")

@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    search_fields=("name",); prepopulated_fields={"slug":("name",)}

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields=("name",); prepopulated_fields={"slug":("name",)}
