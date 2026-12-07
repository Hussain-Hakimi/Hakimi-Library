from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.views.decorators.cache import cache_page
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.permissions import (
    CanPublishArticles,
    IsEditorOrAdministrator,
)
from apps.audit.models import AuditLog
from .models import Article, ArticleCategory, ArticleTag
from .serializers import (
    ArticleCategorySerializer,
    ArticleDetailSerializer,
    ArticleListSerializer,
)
from .storage import article_storage_key, article_upload_url


MAX_IMAGE_BYTES = 10 * 1024 * 1024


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
                    if isinstance(attr_value, str) and attr_value.lower().startswith(
                        ("javascript:", "vbscript:", "data:text/html")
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
        "cover_image_key",
        "cover_image_url",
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
    if "category" in data:
        article.category = get_object_or_404(
            ArticleCategory,
            pk=data["category"],
        )
    if not article.slug and article.title:
        article.slug = slugify(article.title, allow_unicode=True)
    article.save()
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
        .prefetch_related("tags")
    )
    search = request.query_params.get("search", "").strip()
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search)
            | Q(excerpt__icontains=search)
            | Q(tags__name__icontains=search)
        ).distinct()
    if category := request.query_params.get("category"):
        queryset = queryset.filter(category__slug=category)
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
@cache_page(300)
def article_category_list(request):
    categories = (
        ArticleCategory.objects.annotate(
            article_count=Count(
                "articles",
                filter=Q(articles__status=Article.Status.PUBLISHED),
            )
        )
        .filter(article_count__gt=0)
    )
    return Response(ArticleCategorySerializer(categories, many=True).data)


@api_view(["GET", "POST"])
@permission_classes([IsEditorOrAdministrator])
def admin_article_list_create(request):
    if request.method == "GET":
        queryset = (
            Article.objects.select_related("author", "category")
            .prefetch_related("tags")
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
    audit(request, "article_create", article)
    return Response(ArticleDetailSerializer(article).data, status=201)


@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsEditorOrAdministrator])
def admin_article_detail(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method == "GET":
        return Response(ArticleDetailSerializer(article).data)
    if request.method == "DELETE":
        audit(request, "article_delete", article)
        article.delete()
        return Response(status=204)
    if request.data.get("status") == Article.Status.PUBLISHED:
        if not (
            request.user.role in {request.user.Role.SUPER_ADMIN, request.user.Role.ADMIN}
            or request.user.can_publish_articles
        ):
            return Response(
                {"detail": "You do not have permission to publish articles."},
                status=403,
            )
    article = article_from_request(article, request.data)
    audit(request, "article_update", article)
    return Response(ArticleDetailSerializer(article).data)


@api_view(["POST"])
@permission_classes([CanPublishArticles])
def admin_article_publish(request, pk):
    article = get_object_or_404(Article, pk=pk)
    article.status = Article.Status.PUBLISHED
    article.save()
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
    try:
        size = int(request.data.get("size_bytes"))
    except (TypeError, ValueError):
        return Response({"detail": "size_bytes is required."}, status=400)
    if not 0 < size <= MAX_IMAGE_BYTES:
        return Response(
            {"detail": "File size must be between 1 byte and 10 MB."},
            status=400,
        )
    namespace = (
        "articles/covers"
        if request.data.get("purpose") == "cover"
        else "articles/inline"
    )
    key = article_storage_key(filename, namespace)
    try:
        url = article_upload_url(key, content_type)
    except (ValueError, Exception) as exc:
        return Response({"detail": str(exc)}, status=400)
    return Response(
        {"storage_key": key, "upload_url": url, "expires_in": 900},
        status=201,
    )
