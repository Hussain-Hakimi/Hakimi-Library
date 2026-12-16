from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.catalog.models import Book
from .models import BookDownload, Favorite, ReadingHistory, ReadingProgress
from .serializers import FavoriteSerializer, ReadingHistorySerializer, ReadingProgressSerializer, ReadingProgressUpdateSerializer


def readable_book_or_404(slug):
    return get_object_or_404(Book, slug=slug, is_published=True, is_readable=True, rights_review_status=Book.ReviewStatus.APPROVED, rights_status__in=[Book.RightsStatus.PUBLIC_DOMAIN, Book.RightsStatus.OPEN_ACCESS, Book.RightsStatus.CREATIVE_COMMONS, Book.RightsStatus.PERMISSION_GRANTED])


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def favorites(request):
    if request.method == "GET":
        queryset = Favorite.objects.filter(user=request.user).select_related("book").prefetch_related("book__authors", "book__categories")
        return Response(FavoriteSerializer(queryset, many=True).data)
    book = get_object_or_404(Book, slug=request.data.get("slug"), is_published=True, rights_review_status=Book.ReviewStatus.APPROVED)
    favorite, created = Favorite.objects.get_or_create(user=request.user, book=book)
    return Response(FavoriteSerializer(favorite).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def favorite_detail(request, slug):
    deleted, _ = Favorite.objects.filter(user=request.user, book__slug=slug).delete()
    return Response(status=status.HTTP_204_NO_CONTENT if deleted else status.HTTP_404_NOT_FOUND)


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def progress(request, slug=None):
    if request.method == "GET" and slug is None:
        items = ReadingProgress.objects.filter(user=request.user).select_related("book").prefetch_related("book__authors", "book__categories")
        return Response(ReadingProgressSerializer(items, many=True).data)
    book = readable_book_or_404(slug)
    item, _ = ReadingProgress.objects.get_or_create(user=request.user, book=book)
    if request.method == "PATCH":
        serializer = ReadingProgressUpdateSerializer(item, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
    return Response(ReadingProgressSerializer(item).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def history(request):
    entries = ReadingHistory.objects.filter(user=request.user).select_related("book").prefetch_related("book__authors", "book__categories")[:30]
    progress_by_book = {item.book_id: item for item in ReadingProgress.objects.filter(user=request.user, book_id__in=[entry.book_id for entry in entries])}
    for entry in entries:
        entry.book._progress_for_user = progress_by_book.get(entry.book_id)
    return Response(ReadingHistorySerializer(entries, many=True).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def start_reading(request, slug):
    book = readable_book_or_404(slug)
    with transaction.atomic():
        ReadingHistory.objects.update_or_create(user=request.user, book=book)
        progress, _ = ReadingProgress.objects.get_or_create(user=request.user, book=book)
    try:
        from apps.ingestion.models import BookFile
        from apps.ingestion.storage import download_url
        file = book.file
        if file.status != BookFile.UploadStatus.VERIFIED:
            raise BookFile.DoesNotExist
        signed_url = download_url(file.storage_key)
    except (AttributeError, BookFile.DoesNotExist):
        return Response({"book": book.slug, "progress": ReadingProgressSerializer(progress).data, "signed_url": None, "detail": "A verified private PDF has not been attached to this book."})
    except ImproperlyConfigured:
        return Response({"book": book.slug, "progress": ReadingProgressSerializer(progress).data, "signed_url": None, "detail": "Private file storage is not configured."})
    except Exception:
        return Response({"detail": "Private file storage is temporarily unavailable."}, status=503)
    return Response({"book": book.slug, "progress": ReadingProgressSerializer(progress).data, "signed_url": signed_url, "detail": "Time-limited reader access granted."})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def download_book(request, slug):
    """Issue a short-lived PDF URL and record only successful URL issuance."""
    book = get_object_or_404(
        Book,
        slug=slug,
        is_published=True,
        is_downloadable=True,
        rights_review_status=Book.ReviewStatus.APPROVED,
        rights_status__in=[Book.RightsStatus.PUBLIC_DOMAIN, Book.RightsStatus.OPEN_ACCESS, Book.RightsStatus.CREATIVE_COMMONS, Book.RightsStatus.PERMISSION_GRANTED],
    )
    try:
        from apps.ingestion.models import BookFile
        from apps.ingestion.storage import download_url
        file = book.file
        if file.status != BookFile.UploadStatus.VERIFIED:
            raise BookFile.DoesNotExist
        signed_url = download_url(file.storage_key)
    except (AttributeError, BookFile.DoesNotExist):
        return Response({"detail": "A verified private PDF is not available for download."}, status=404)
    except ImproperlyConfigured:
        return Response({"detail": "Private file storage is not configured."}, status=503)
    except Exception:
        return Response({"detail": "Private file storage is temporarily unavailable."}, status=503)
    BookDownload.objects.create(user=request.user, book=book)
    return Response({"signed_url": signed_url, "detail": "A time-limited download link was issued."})
