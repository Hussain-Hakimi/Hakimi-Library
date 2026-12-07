from django.contrib import admin
from .models import Article, ArticleCategory, ArticleTag


@admin.register(ArticleCategory)
class ArticleCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(ArticleTag)
class ArticleTagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "language",
        "status",
        "featured",
        "author",
        "published_at",
        "updated_at",
    )
    list_filter = ("status", "featured", "language", "category")
    search_fields = ("title", "slug", "excerpt", "author__username")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("tags",)
    readonly_fields = ("created_at", "updated_at", "published_at")
    fieldsets = (
        (None, {"fields": ("title", "slug", "excerpt", "content", "author", "category", "tags")}),
        ("Media", {"fields": ("cover_image_key", "cover_image_url")}),
        ("Publishing", {"fields": ("language", "status", "featured", "published_at")}),
        ("SEO", {"fields": ("seo_title", "seo_description")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )
