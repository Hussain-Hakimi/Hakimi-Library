from django.db.models import Count, Q
from django.views.decorators.cache import cache_page
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Book, Category
from .serializers import BookDetailSerializer, BookListSerializer, CategorySerializer


class CatalogPagination(PageNumberPagination):
    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 48


@api_view(["GET"])
@permission_classes([AllowAny])
@cache_page(60)
def book_list(request):
    queryset = Book.objects.filter(is_published=True, rights_review_status=Book.ReviewStatus.APPROVED).select_related().prefetch_related("authors", "categories")
    search = request.query_params.get("search", "").strip()
    if search:
        queryset = queryset.filter(Q(title__icontains=search) | Q(title_en__icontains=search) | Q(title_fa__icontains=search) | Q(description__icontains=search) | Q(authors__name__icontains=search) | Q(authors__name_en__icontains=search) | Q(authors__name_fa__icontains=search)).distinct()
    if category := request.query_params.get("category"):
        queryset = queryset.filter(categories__slug=category)
    if language := request.query_params.get("language"):
        queryset = queryset.filter(language=language)
    ordering = request.query_params.get("ordering", "newest")
    ordering_map = {"newest": "-created_at", "title": "title", "popular": "-view_count"}
    queryset = queryset.order_by(ordering_map.get(ordering, "-created_at"))
    paginator = CatalogPagination()
    page = paginator.paginate_queryset(queryset, request)
    return paginator.get_paginated_response(BookListSerializer(page, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def book_detail(request, slug):
    book = get_object_or_404(Book.objects.filter(is_published=True, rights_review_status=Book.ReviewStatus.APPROVED).prefetch_related("authors", "categories"), slug=slug)
    return Response(BookDetailSerializer(book).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def category_list(request):
    categories = Category.objects.annotate(book_count=Count("books", filter=Q(books__is_published=True, books__rights_review_status=Book.ReviewStatus.APPROVED)))
    return Response(CategorySerializer(categories, many=True).data)
