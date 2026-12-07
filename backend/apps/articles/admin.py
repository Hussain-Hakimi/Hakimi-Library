from django.contrib import admin
from apps.accounts.models import User
from .models import Article, ArticleCategory, ArticleMedia, ArticleTag


@admin.register(ArticleCategory)
class ArticleCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role in {
            User.Role.SUPER_ADMIN,
            User.Role.ADMIN,
            User.Role.EDITOR,
        }

    def has_add_permission(self, request):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_delete_permission(self, request, obj=None):
        return self.has_module_permission(request)


@admin.register(ArticleTag)
class ArticleTagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role in {
            User.Role.SUPER_ADMIN,
            User.Role.ADMIN,
            User.Role.EDITOR,
        }

    def has_add_permission(self, request):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_delete_permission(self, request, obj=None):
        return self.has_module_permission(request)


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

    def has_module_permission(self, request):
        return request.user.is_authenticated and request.user.role in {
            User.Role.SUPER_ADMIN,
            User.Role.ADMIN,
            User.Role.EDITOR,
        }

    def has_add_permission(self, request):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_delete_permission(self, request, obj=None):
        if not self.has_module_permission(request):
            return False
        if (
            obj
            and obj.status == Article.Status.PUBLISHED
            and request.user.role == User.Role.EDITOR
            and not request.user.can_publish_articles
        ):
            return False
        return True

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if (
            request.user.role == User.Role.EDITOR
            and not request.user.can_publish_articles
        ):
            fields.append("status")
        return fields

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial["author"] = request.user.pk
        return initial

    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user
        if request.user.role == User.Role.EDITOR and not request.user.can_publish_articles:
            previous_status = (
                Article.objects.get(pk=obj.pk).status if change else Article.Status.DRAFT
            )
            if obj.status != previous_status and (
                obj.status == Article.Status.PUBLISHED
                or previous_status == Article.Status.PUBLISHED
            ):
                from django.core.exceptions import ValidationError

                raise ValidationError(
                    "You do not have permission to change publishing status."
                )
        super().save_model(request, obj, form, change)


@admin.register(ArticleMedia)
class ArticleMediaAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "article", "purpose", "verified", "created_at")
    list_filter = ("purpose", "verified", "content_type")
    search_fields = ("original_filename", "storage_key", "article__title")
    readonly_fields = (
        "article",
        "uploaded_by",
        "storage_key",
        "original_filename",
        "content_type",
        "size_bytes",
        "purpose",
        "verified",
        "created_at",
        "public_id",
    )

    def has_add_permission(self, request):
        return False

    def has_module_permission(self, request):
        return request.user.is_superuser or request.user.role in {
            User.Role.SUPER_ADMIN,
            User.Role.ADMIN,
        }

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in {
            User.Role.SUPER_ADMIN,
            User.Role.ADMIN,
        }

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in {
            User.Role.SUPER_ADMIN,
            User.Role.ADMIN,
        }
