from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.views.decorators.cache import cache_page
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.permissions import (
    CanPublishArticles,
    IsEditorOrAdministrator,
)
from apps.accounts.models import User
from apps.audit.models import AuditLog
from .models import Article, ArticleCategory, ArticleMedia, ArticleTag
from .serializers import (
    ArticleCategorySerializer,
    ArticleDetailSerializer,
    ArticleListSerializer,
)
from .storage import (
    article_object_prefix,
    article_object_signature,
    article_object_sha256,
    article_storage_key,
    article_upload_url,
    head_article_object,
    image_type_matches,
    read_article_object,
)


MAX_IMAGE_BYTES = 10 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


class ArticlePagination(PageNumberPagination):
    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 48


def audit(request, action, article, detail=None):
    AuditLog.objects.create(
        actor=request.user,
        action=action,
        target_type="Article",
        target_id=str(article.pk),
        detail=detail or {},
    )


def validation_response(exc):
    return Response(
        {"detail": exc.messages[0], "errors": exc.message_dict},
        status=400,
    )


def sanitize_content(value):
    if isinstance(value, dict):
        node_type = value.get("type")
        if node_type in {"script", "iframe", "object", "embed"}:
            return None
        cleaned = {}
        for key, item in value.items():
            if key in {"html", "class", "style"}:
                continue
            if key == "attrs" and isinstance(item, dict):
                attrs = {}
                for attr_key, attr_value in item.items():
                    if attr_key not in {"href", "src", "alt", "title", "media_id"}:
                        continue
                    if attr_key in {"href", "src"} and isinstance(attr_value, str):
                        value = attr_value.strip()
                        lowered = value.lower()
                        if lowered.startswith(
                            ("javascript:", "vbscript:", "data:", "//")
                        ):
                            continue
                        if (
                            value.startswith("//")
                            or value.startswith("/\\")
                            or "\\" in value
                            or (
                                not value.startswith("/")
                                and not lowered.startswith(
                                    ("https://", "http://", "mailto:")
                                )
                            )
                        ):
                            continue
                    attrs[attr_key] = attr_value
                cleaned[key] = attrs
            else:
                cleaned_item = sanitize_content(item)
                if cleaned_item is not None:
                    cleaned[key] = cleaned_item
        return cleaned
    if isinstance(value, list):
        cleaned_list = []
        for item in value:
            cleaned_item = sanitize_content(item)
            if cleaned_item is not None:
                cleaned_list.append(cleaned_item)
        return cleaned_list
    if isinstance(value, str):
        if value.lower().startswith(("javascript:", "vbscript:", "data:text/html")):
            return None
    return value


def article_from_request(article, data):
    for field in (
        "title",
        "slug",
        "excerpt",
        "language",
        "status",
        "featured",
        "seo_title",
        "seo_description",
    ):
        if field in data:
            setattr(article, field, data[field])
    if "content" in data:
        article.content = sanitize_content(data["content"]) or {}
    if "cover_media_id" in data:
        if not data["cover_media_id"]:
            article.cover_image_key = ""
            article.cover_image_url = ""
        else:
            media = get_object_or_404(
                ArticleMedia,
                public_id=data["cover_media_id"],
                article=article,
                purpose=ArticleMedia.Purpose.COVER,
                verified=True,
            )
            article.cover_image_key = media.storage_key
            article.cover_image_url = f"/api/articles/media/{media.public_id}/"
    if "category" in data:
        article.category = get_object_or_404(
            ArticleCategory,
            pk=data["category"],
        )
    if not article.slug and article.title:
        article.slug = slugify(article.title, allow_unicode=True)
    article.save()
    if "categories" in data or "category_ids" in data:
        raw_ids = data.get("category_ids", data.get("categories", []))
        if not isinstance(raw_ids, list):
            raise ValidationError({"categories": ["Choose one or more valid categories."]})
        try:
            category_ids = [int(value) for value in raw_ids]
        except (TypeError, ValueError):
            raise ValidationError({"categories": ["Choose valid category identifiers."]})
        if len(category_ids) != len(set(category_ids)) or ArticleCategory.objects.filter(pk__in=category_ids).count() != len(category_ids):
            raise ValidationError({"categories": ["One or more selected categories do not exist."]})
        if category_ids:
            article.categories.set(category_ids)
            # Keep the legacy primary category in sync for older clients.
            article.category_id = category_ids[0]
            article.save(update_fields=["category"])
    elif "category" in data or not article.categories.exists():
        article.categories.set([article.category])
    if "tags" in data:
        tags = []
        for item in data["tags"]:
            if isinstance(item, int):
                tag = get_object_or_404(ArticleTag, pk=item)
            else:
                name = str(item).strip()
                if not name:
                    continue
                tag, _ = ArticleTag.objects.get_or_create(
                    name=name,
                    defaults={"slug": slugify(name, allow_unicode=True)},
                )
            tags.append(tag)
        article.tags.set(tags)
    return article


@api_view(["GET"])
@permission_classes([AllowAny])
@cache_page(60)
def article_list(request):
    queryset = (
        Article.objects.filter(status=Article.Status.PUBLISHED)
        .select_related("author", "category")
        .prefetch_related("tags", "categories")
    )
    search = request.query_params.get("search", "").strip()
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search)
            | Q(excerpt__icontains=search)
            | Q(tags__name__icontains=search)
        ).distinct()
    if category := request.query_params.get("category"):
        queryset = queryset.filter(Q(category__slug=category) | Q(categories__slug=category)).distinct()
    if language := request.query_params.get("language"):
        queryset = queryset.filter(language=language)
    if request.query_params.get("featured") == "true":
        queryset = queryset.filter(featured=True)
    queryset = queryset.order_by("-published_at", "-created_at")
    paginator = ArticlePagination()
    page = paginator.paginate_queryset(queryset, request)
    return paginator.get_paginated_response(ArticleListSerializer(page, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def article_detail(request, slug):
    article = get_object_or_404(
        Article.objects.select_related("author", "category").prefetch_related("tags"),
        slug=slug,
        status=Article.Status.PUBLISHED,
    )
    return Response(ArticleDetailSerializer(article).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def article_category_list(request):
    categories = (
        ArticleCategory.objects.annotate(
            article_count=Count(
                "categorized_articles",
                filter=Q(categorized_articles__status=Article.Status.PUBLISHED),
                distinct=True,
            )
        )
    )
    return Response(ArticleCategorySerializer(categories, many=True).data)


@api_view(["GET", "POST", "PATCH", "DELETE"])
@permission_classes([IsEditorOrAdministrator])
def admin_article_category_list(request):
    if request.method != "GET" and not (
        request.user.is_superuser or request.user.role in {User.Role.SUPER_ADMIN, User.Role.ADMIN}
    ):
        return Response({"detail": "Only administrators can manage article categories."}, status=403)

    if request.method == "GET":
        categories = ArticleCategory.objects.annotate(
            article_count=Count("categorized_articles", filter=Q(categorized_articles__status=Article.Status.PUBLISHED), distinct=True)
        )
        return Response(ArticleCategorySerializer(categories, many=True).data)

    if request.method == "POST":
        name = str(request.data.get("name", "")).strip()
        if not name:
            return Response({"detail": "name is required."}, status=400)
        if not str(request.data.get("name_en", "")).strip() or not str(request.data.get("name_fa", "")).strip():
            return Response({"detail": "English and Persian category names are required."}, status=400)
        category = ArticleCategory(
            name=name,
            name_en=str(request.data.get("name_en", "")).strip(),
            name_fa=str(request.data.get("name_fa", "")).strip(),
            slug=str(request.data.get("slug", "")).strip() or slugify(name, allow_unicode=True),
            description=str(request.data.get("description", "")),
            description_en=str(request.data.get("description_en", "")),
            description_fa=str(request.data.get("description_fa", "")),
        )
        try:
            category.save()
        except Exception:
            return Response({"detail": "The category name or slug is already in use."}, status=409)
        audit(request, "article_category_create", category)
        return Response(ArticleCategorySerializer(category).data, status=201)

    category = get_object_or_404(ArticleCategory, pk=request.data.get("id"))
    if request.method == "DELETE":
        if category.articles.exists() or category.categorized_articles.exists():
            return Response({"detail": "Move or remove articles in this category before deleting it."}, status=409)
        audit(request, "article_category_delete", category)
        category.delete()
        return Response(status=204)

    allowed = {"name", "name_en", "name_fa", "slug", "description", "description_en", "description_fa"}
    changes = {key: value.strip() if isinstance(value, str) else value for key, value in request.data.items() if key in allowed}
    for key, value in changes.items():
        setattr(category, key, value)
    if not category.name_en.strip() or not category.name_fa.strip():
        return Response({"detail": "English and Persian category names are required."}, status=400)
    try:
        category.save()
    except Exception:
        return Response({"detail": "The category could not be saved. Check that its name and slug are unique."}, status=400)
    audit(request, "article_category_update", category, changes)
    return Response(ArticleCategorySerializer(category).data)


@api_view(["GET", "POST"])
@permission_classes([IsEditorOrAdministrator])
def admin_article_list_create(request):
    if request.method == "GET":
        queryset = (
            Article.objects.select_related("author", "category")
            .prefetch_related("tags", "categories")
            .order_by("-updated_at")
        )
        search = request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(excerpt__icontains=search)
            )
        if request.query_params.get("status"):
            queryset = queryset.filter(status=request.query_params["status"])
        paginator = ArticlePagination()
        page = paginator.paginate_queryset(queryset, request)
        return paginator.get_paginated_response(
            ArticleListSerializer(page, many=True).data
        )
    category_id = request.data.get("category")
    if not category_id:
        return Response({"detail": "category is required."}, status=400)
    category = get_object_or_404(ArticleCategory, pk=category_id)
    title = str(request.data.get("title", "")).strip()
    if not title:
        return Response({"detail": "title is required."}, status=400)
    try:
        article = Article.objects.create(
            title=title,
            excerpt=str(request.data.get("excerpt", "")),
            content=sanitize_content(request.data.get("content", {}) or {}) or {},
            author=request.user,
            category=category,
            language=request.data.get("language", Article.Language.PERSIAN),
            status=Article.Status.DRAFT,
            featured=bool(request.data.get("featured", False)),
            seo_title=str(request.data.get("seo_title", "")),
            seo_description=str(request.data.get("seo_description", "")),
        )
        article = article_from_request(article, request.data)
    except ValidationError as exc:
        return validation_response(exc)
    audit(request, "article_create", article)
    return Response(ArticleDetailSerializer(article).data, status=201)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsEditorOrAdministrator])
def admin_article_detail(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method == "GET":
        return Response(ArticleDetailSerializer(article).data)
    if request.method == "DELETE":
        if article.status == Article.Status.PUBLISHED and not (
            request.user.role in {User.Role.SUPER_ADMIN, User.Role.ADMIN}
            or request.user.can_publish_articles
        ):
            return Response(
                {"detail": "You do not have permission to delete a published article."},
                status=403,
            )
        audit(request, "article_delete", article)
        article.delete()
        return Response(status=204)
    if "status" in request.data and request.data["status"] != article.status:
        if not (
            request.user.role in {User.Role.SUPER_ADMIN, User.Role.ADMIN}
            or request.user.can_publish_articles
        ):
            return Response(
                {"detail": "You do not have permission to change publishing status."},
                status=403,
            )
    try:
        article = article_from_request(article, request.data)
    except ValidationError as exc:
        return validation_response(exc)
    audit(request, "article_update", article)
    return Response(ArticleDetailSerializer(article).data)


@api_view(["POST"])
@permission_classes([CanPublishArticles])
def admin_article_publish(request, pk):
    article = get_object_or_404(Article, pk=pk)
    article.status = Article.Status.PUBLISHED
    try:
        article.save()
    except ValidationError as exc:
        return validation_response(exc)
    audit(request, "article_publish", article)
    return Response(ArticleDetailSerializer(article).data)


@api_view(["POST"])
@permission_classes([CanPublishArticles])
def admin_article_unpublish(request, pk):
    article = get_object_or_404(Article, pk=pk)
    article.status = Article.Status.DRAFT
    article.save()
    audit(request, "article_unpublish", article)
    return Response(ArticleDetailSerializer(article).data)


@api_view(["POST"])
@permission_classes([IsEditorOrAdministrator])
def admin_article_media_upload(request):
    filename = str(request.data.get("filename", "")).strip()
    content_type = str(request.data.get("content_type", "")).strip().lower()
    article = get_object_or_404(Article, pk=request.data.get("article_id"))
    if not filename or len(filename) > 255:
        return Response({"detail": "A valid filename is required."}, status=400)
    if content_type not in IMAGE_TYPES:
        return Response(
            {"detail": "Only JPEG, PNG, and WebP images are allowed."},
            status=400,
        )
    try:
        size = int(request.data.get("size_bytes"))
    except (TypeError, ValueError):
        return Response({"detail": "size_bytes is required."}, status=400)
    if not 0 < size <= MAX_IMAGE_BYTES:
        return Response(
            {"detail": "File size must be between 1 byte and 10 MB."},
            status=400,
        )
    purpose = (
        ArticleMedia.Purpose.COVER
        if request.data.get("purpose") == "cover"
        else ArticleMedia.Purpose.INLINE
    )
    namespace = (
        "articles/covers"
        if purpose == ArticleMedia.Purpose.COVER
        else "articles/inline"
    )
    key = article_storage_key(filename, namespace)
    media = ArticleMedia.objects.create(
        article=article,
        uploaded_by=request.user,
        storage_key=key,
        original_filename=filename,
        content_type=content_type,
        size_bytes=size,
        purpose=purpose,
    )
    try:
        url = article_upload_url(key, content_type)
    except ImproperlyConfigured as exc:
        media.delete()
        return Response({"detail": str(exc)}, status=503)
    except BotoCoreError:
        media.delete()
        raise
    return Response(
        {
            "public_id": media.public_id,
            "storage_key": key,
            "upload_url": url,
            "expires_in": 900,
        },
        status=201,
    )


@api_view(["POST"])
@permission_classes([IsEditorOrAdministrator])
def admin_article_media_verify(request, public_id):
    media = get_object_or_404(
        ArticleMedia.objects.select_related("article"),
        public_id=public_id,
    )
    try:
        metadata = head_article_object(media.storage_key)
        signature = article_object_signature(media.storage_key)
    except (ClientError, BotoCoreError):
        return Response({"detail": "Uploaded image could not be read from storage."}, status=400)
    except ImproperlyConfigured:
        return Response({"detail": "Private object storage is not configured."}, status=503)

    stored_size = metadata.get("ContentLength", 0)
    if (
        not article_object_prefix(media.storage_key)
        or stored_size != media.size_bytes
        or not 0 < stored_size <= MAX_IMAGE_BYTES
        or metadata.get("ContentType") != media.content_type
        or not image_type_matches(media.content_type, signature)
    ):
        return Response(
            {"detail": "Storage image failed type, signature, or size validation."},
            status=400,
        )

    try:
        checksum = article_object_sha256(media.storage_key)
    except (ClientError, BotoCoreError):
        return Response({"detail": "Image checksum could not be calculated from storage."}, status=400)
    media.sha256 = checksum
    media.verified = True
    media.save(update_fields=["sha256", "verified"])
    audit(request, "article_media_verify", media.article, {"media_id": str(media.public_id)})
    return Response(
        {
            "public_id": media.public_id,
            "url": f"/api/articles/media/{media.public_id}/",
            "purpose": media.purpose,
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def article_media(request, public_id):
    media = get_object_or_404(
        ArticleMedia.objects.select_related("article"),
        public_id=public_id,
        verified=True,
    )
    if media.article.status != Article.Status.PUBLISHED:
        user = request.user
        if not (
            user.is_authenticated
            and user.is_active
            and not user.is_suspended
            and user.role in {User.Role.SUPER_ADMIN, User.Role.ADMIN, User.Role.EDITOR}
        ):
            return Response(status=404)
    try:
        contents = read_article_object(media.storage_key)
    except ImproperlyConfigured as exc:
        return Response({"detail": str(exc)}, status=503)
    except (ClientError, BotoCoreError):
        return Response({"detail": "Article image is temporarily unavailable."}, status=503)
    response = HttpResponse(contents, content_type=media.content_type)
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Disposition"] = "inline"
    response["Cache-Control"] = (
        "public, max-age=3600"
        if media.article.status == Article.Status.PUBLISHED
        else "private, no-store"
    )
    return response


def referenced_media_ids(content):
    result = set()
    if isinstance(content, dict):
        attrs = content.get("attrs")
        if isinstance(attrs, dict) and attrs.get("media_id"):
            result.add(str(attrs["media_id"]))
        for value in content.values():
            result.update(referenced_media_ids(value))
    elif isinstance(content, list):
        for value in content:
            result.update(referenced_media_ids(value))
    return result
