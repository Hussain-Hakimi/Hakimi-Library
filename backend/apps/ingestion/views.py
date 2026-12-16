import csv
import hashlib
import io
from datetime import timedelta
from uuid import uuid4
from pathlib import PurePosixPath
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from apps.accounts.models import User
from apps.accounts.permissions import IsAdministrator, IsEditorOrAdministrator, IsModeratorOrAdministrator, IsSuperAdministrator
from apps.articles.models import PendingStorageDeletion
from apps.audit.models import AuditLog
from apps.catalog.models import Author, Book, Category
from .models import BookAsset, BookFile, BookUploadSession, BulkImport, BulkImportItem
from .serializers import BookFileSerializer, BulkImportSerializer
from botocore.exceptions import BotoCoreError, ClientError
from .storage import (
    delete_object,
    head_object,
    pdf_signature,
    sha256_object,
    storage_key,
    upload_url,
    asset_storage_key,
    asset_upload_url,
    asset_signature,
    asset_download_url,
    asset_key_is_valid,
    image_signature_matches,
    pdf_page_count,
)

MAX_FILE_BYTES = 100 * 1024 * 1024


def _field_error(field, detail, solution):
    return Response(
        {"detail": detail, "field_errors": {field: [detail]}, "solution": solution},
        status=status.HTTP_400_BAD_REQUEST,
    )

def _valid_isbn10(value):
    if len(value) != 10 or not (value[:9].isdigit() and (value[-1].isdigit() or value[-1] == "X")):
        return False
    digits = [10 if char == "X" else int(char) for char in value]
    return sum((10 - index) * digit for index, digit in enumerate(digits)) % 11 == 0


def _valid_isbn13(value):
    if len(value) != 13 or not value.isdigit():
        return False
    checksum = sum(int(digit) * (1 if index % 2 == 0 else 3) for index, digit in enumerate(value[:12]))
    return (10 - checksum % 10) % 10 == int(value[-1])


MAX_ASSET_BYTES = 10 * 1024 * 1024
BOOK_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
BOOK_EVIDENCE_TYPES = BOOK_IMAGE_TYPES | {"application/pdf"}


def audit(request, action, target, detail=None):
    AuditLog.objects.create(actor=request.user, action=action, target_type=target.__class__.__name__, target_id=str(target.pk), detail=detail or {})


BOOK_SESSION_TTL = timedelta(days=7)
BOOK_METADATA_FIELDS = {
    "title", "title_en", "title_fa", "original_title", "original_language",
    "authors", "authors_en", "authors_fa", "language", "category_ids",
    "description", "short_description", "publication_year", "publisher",
    "edition", "isbn10", "isbn13", "page_count", "keywords",
    "cover_image_url", "source_of_pdf", "rights_holder",
    "distribution_permission", "permission_source", "rights_evidence_url", "license_name",
}


def _session_payload(session):
    return {
        "id": session.pk,
        "filename": session.original_filename,
        "size_bytes": session.size_bytes,
        "status": session.status,
        "metadata": session.metadata,
        "failure_reason": session.failure_reason,
        "expires_at": session.expires_at.isoformat(),
        "book_id": session.finalized_book_id,
        "sha256": session.sha256,
        "pdf_page_count": session.metadata.get("page_count"),
        "assets": [{
            "public_id": str(asset.public_id),
            "kind": asset.kind,
            "filename": asset.original_filename,
            "content_type": asset.content_type,
            "size_bytes": asset.size_bytes,
            "sha256": asset.sha256,
            "status": asset.status,
            "url": f"/api/books/media/{asset.public_id}/" if asset.kind == BookAsset.Kind.COVER and asset.status == BookAsset.Status.VERIFIED else "",
        } for asset in session.assets.all()],
    }


def _owned_session(request, pk, lock=False):
    queryset = BookUploadSession.objects
    if lock:
        queryset = queryset.select_for_update()
    return get_object_or_404(queryset, pk=pk, created_by=request.user)


@api_view(["GET", "POST"])
@permission_classes([IsAdministrator])
def create_book_upload_session(request):
    if request.method == "GET":
        sessions = BookUploadSession.objects.filter(
            created_by=request.user,
            expires_at__gt=timezone.now(),
        ).exclude(status=BookUploadSession.Status.FINALIZED).order_by("-updated_at")[:20]
        return Response([_session_payload(session) for session in sessions])
    filename = str(request.data.get("filename", "")).strip()
    try:
        size = int(request.data.get("size_bytes"))
    except (TypeError, ValueError):
        return Response({"detail": "A valid PDF size is required."}, status=400)
    safe_name = PurePosixPath(filename.replace("\\", "/")).name
    if not safe_name or len(safe_name) > 255 or not safe_name.lower().endswith(".pdf"):
        return Response({"detail": "Choose a PDF file with a valid filename."}, status=400)
    if not 0 < size <= MAX_FILE_BYTES:
        return Response({"detail": "File size must be between 1 byte and 100 MB."}, status=400)
    session = BookUploadSession.objects.create(
        created_by=request.user,
        storage_key=f"book-staging/{uuid4()}/{safe_name}",
        original_filename=safe_name,
        size_bytes=size,
        expires_at=timezone.now() + BOOK_SESSION_TTL,
    )
    audit(request, "create_book_upload_session", session)
    return Response(_session_payload(session), status=201)


@api_view(["GET"])
@permission_classes([IsAdministrator])
def get_book_upload_session(request, pk):
    session = _owned_session(request, pk)
    if session.expires_at <= timezone.now() and session.status != BookUploadSession.Status.FINALIZED:
        return Response({"detail": "This upload session has expired. Start a new upload."}, status=410)
    return Response(_session_payload(session))


@api_view(["POST"])
@permission_classes([IsAdministrator])
def authorize_book_session_upload(request, pk):
    session = _owned_session(request, pk)
    if session.expires_at <= timezone.now() or session.status == BookUploadSession.Status.FINALIZED:
        return Response({"detail": "This upload session is expired or already finalized."}, status=409)
    if session.status == BookUploadSession.Status.VERIFIED:
        return Response({"detail": "This PDF is already verified."}, status=409)
    try:
        url = upload_url(session.storage_key)
    except (ImproperlyConfigured, BotoCoreError, ClientError):
        return Response({"detail": "Private object storage is temporarily unavailable."}, status=503)
    session.status = BookUploadSession.Status.UPLOADING
    session.failure_reason = ""
    session.save(update_fields=["status", "failure_reason", "updated_at"])
    return Response({"upload_url": url, "expires_in": 900})


@api_view(["POST"])
@permission_classes([IsAdministrator])
def verify_book_session_upload(request, pk):
    session = _owned_session(request, pk)
    if session.expires_at <= timezone.now() or session.status == BookUploadSession.Status.FINALIZED:
        return Response({"detail": "This upload session is expired or already finalized."}, status=409)
    try:
        metadata = head_object(session.storage_key)
        signature = pdf_signature(session.storage_key)
        stored_size = metadata.get("ContentLength", 0)
        if (
            metadata.get("ContentType") != "application/pdf"
            or stored_size != session.size_bytes
            or not 0 < stored_size <= MAX_FILE_BYTES
            or not signature.startswith(b"%PDF-")
        ):
            raise ValueError("The uploaded object failed PDF type, signature, or size validation.")
        checksum = sha256_object(session.storage_key)
        try:
            extracted_page_count = pdf_page_count(session.storage_key)
        except Exception:
            extracted_page_count = None
    except ValueError as exc:
        session.status = BookUploadSession.Status.FAILED
        session.failure_reason = str(exc)
        session.save(update_fields=["status", "failure_reason", "updated_at"])
        return Response({"detail": str(exc)}, status=400)
    except (ClientError, BotoCoreError):
        session.status = BookUploadSession.Status.FAILED
        session.failure_reason = "The uploaded PDF could not be read from private storage. You can retry."
        session.save(update_fields=["status", "failure_reason", "updated_at"])
        return Response({"detail": session.failure_reason}, status=400)
    except ImproperlyConfigured:
        return Response({"detail": "Private object storage is not configured."}, status=503)

    session.status = BookUploadSession.Status.VERIFIED
    session.sha256 = checksum
    session.verified_at = timezone.now()
    session.failure_reason = ""
    if extracted_page_count and not session.metadata.get("page_count"):
        session.metadata = {**session.metadata, "page_count": extracted_page_count}
    session.save(update_fields=["status", "sha256", "verified_at", "failure_reason", "metadata", "updated_at"])
    audit(request, "verify_book_upload_session", session, {"sha256": checksum})
    return Response(_session_payload(session))


@api_view(["PATCH"])
@permission_classes([IsAdministrator])
def save_book_upload_metadata(request, pk):
    session = _owned_session(request, pk)
    if session.expires_at <= timezone.now() or session.status == BookUploadSession.Status.FINALIZED:
        return Response({"detail": "This upload session is expired or already finalized."}, status=409)

    metadata = {**session.metadata, **{key: request.data[key] for key in BOOK_METADATA_FIELDS if key in request.data}}
    title_en = str(metadata.get("title_en", "")).strip()
    title_fa = str(metadata.get("title_fa", "")).strip()
    title = str(metadata.get("title", "")).strip() or title_en or title_fa
    if not title or len(title) > 500 or len(title_en) > 500 or len(title_fa) > 500:
        return _field_error("title_en", "Enter at least one book title (English or Persian), up to 500 characters.", "Complete the English or Persian title field; each title must be 500 characters or fewer.")
    metadata.update({"title": title, "title_en": title_en, "title_fa": title_fa})

    # Accept legacy string author lists and the new bilingual author objects.
    raw_authors = metadata.get("authors", [])
    authors_en = metadata.get("authors_en", [])
    authors_fa = metadata.get("authors_fa", [])
    if not isinstance(raw_authors, list) or not isinstance(authors_en, list) or not isinstance(authors_fa, list):
        return _field_error("authors_en", "Author names must be supplied as text lists.", "Enter at least one author name in English or Persian.")
    if any(not isinstance(value, str) for value in authors_en + authors_fa):
        return _field_error("authors_en", "Author names must be text.", "Enter author names as text separated by commas.")
    author_entries = []
    count = max(len(raw_authors), len(authors_en), len(authors_fa))
    for index in range(count):
        raw = raw_authors[index] if index < len(raw_authors) else ""
        if isinstance(raw, dict):
            name_en = str(raw.get("name_en", "")).strip()
            name_fa = str(raw.get("name_fa", "")).strip()
            legacy_name = str(raw.get("name", "")).strip()
        elif isinstance(raw, str):
            legacy_name = raw.strip()
            name_en = authors_en[index].strip() if index < len(authors_en) else ""
            name_fa = authors_fa[index].strip() if index < len(authors_fa) else ""
        else:
            return _field_error("authors_en", "Each author must be a valid name.", "Enter author names as plain text separated by commas.")
        canonical = legacy_name or name_en or name_fa
        if not canonical:
            continue
        if max(len(canonical), len(name_en), len(name_fa)) > 255:
            return _field_error("authors_en", "Each author name must be 255 characters or fewer.", "Shorten each author name to 255 characters or fewer.")
        author_entries.append({"name": canonical, "name_en": name_en, "name_fa": name_fa})
    if not author_entries or len(author_entries) > 20:
        return _field_error("authors_en", "Add between 1 and 20 authors.", "Enter at least one author and no more than 20 authors.")
    metadata["authors"] = author_entries
    metadata.pop("authors_en", None)
    metadata.pop("authors_fa", None)

    if metadata.get("language") not in {choice[0] for choice in Book.Language.choices}:
        return _field_error("language", "Choose a valid book language.", "Select one language from the Book language list.")
    original_language = str(metadata.get("original_language", "")).strip()
    if original_language and original_language not in {choice[0] for choice in Book.Language.choices}:
        return _field_error("original_language", "Choose a valid original language.", "Select a listed language or choose Not specified.")
    metadata["original_language"] = original_language

    try:
        year = metadata.get("publication_year")
        metadata["publication_year"] = int(year) if year not in (None, "") else None
        if metadata["publication_year"] is not None and not 1000 <= metadata["publication_year"] <= timezone.now().year + 1:
            raise ValueError
        page_count = metadata.get("page_count")
        metadata["page_count"] = int(page_count) if page_count not in (None, "") else None
        if metadata["page_count"] is not None and not 1 <= metadata["page_count"] <= 1000000:
            raise ValueError
        category_ids = metadata.get("category_ids", [])
        if not isinstance(category_ids, list) or any(not str(value).isdigit() for value in category_ids):
            raise ValueError
        metadata["category_ids"] = [int(value) for value in category_ids]
        if Category.objects.filter(pk__in=metadata["category_ids"]).count() != len(set(metadata["category_ids"])):
            raise ValueError
    except (TypeError, ValueError):
        return _field_error("publication_year", "Check the publication year and numeric metadata.", "Enter a valid publication year and remove invalid numeric values.")

    metadata["isbn10"] = str(metadata.get("isbn10", "")).replace("-", "").replace(" ", "").upper()
    metadata["isbn13"] = str(metadata.get("isbn13", "")).replace("-", "").replace(" ", "")
    if metadata["isbn10"] and not _valid_isbn10(metadata["isbn10"]):
        return Response({"detail": "Enter a valid ISBN-10 including its check digit."}, status=400)
    if metadata["isbn13"] and not _valid_isbn13(metadata["isbn13"]):
        return Response({"detail": "Enter a valid ISBN-13 including its check digit."}, status=400)

    keywords = metadata.get("keywords", [])
    if isinstance(keywords, str):
        keywords = [item.strip() for item in keywords.split(",")]
    if not isinstance(keywords, list) or any(not isinstance(item, str) for item in keywords):
        return Response({"detail": "Keywords must be a list of text values."}, status=400)
    metadata["keywords"] = [item.strip()[:60] for item in keywords if item.strip()][:30]

    for field, limit in {
        "publisher": 255, "edition": 120, "license_name": 255, "source_of_pdf": 500,
        "rights_holder": 500, "permission_source": 500,
        "short_description": 1000,
    }.items():
        metadata[field] = str(metadata.get(field, "")).strip()[:limit]
    metadata["description"] = str(metadata.get("description", "")).strip()
    if len(metadata["description"]) > 20000:
        return Response({"detail": "Description must be 20,000 characters or fewer."}, status=400)
    if metadata.get("distribution_permission", Book.DistributionPermission.UNKNOWN) not in {choice[0] for choice in Book.DistributionPermission.choices}:
        return Response({"detail": "Choose a valid distribution-permission status."}, status=400)
    metadata["cover_image_url"] = str(metadata.get("cover_image_url", "")).strip()
    if metadata["cover_image_url"]:
        try:
            URLValidator()(metadata["cover_image_url"])
        except ValidationError:
            return _field_error("cover_image_url", "Enter a valid cover image URL.", "Use a complete http:// or https:// image URL, or leave it blank.")
    metadata["rights_evidence_url"] = str(metadata.get("rights_evidence_url", "")).strip()
    if metadata["rights_evidence_url"]:
        try:
            URLValidator()(metadata["rights_evidence_url"])
        except ValidationError:
            return _field_error("rights_evidence_url", "Enter a valid rights-evidence URL.", "Use the complete source URL beginning with https://, or leave it blank until rights review.")

    session.metadata = metadata
    session.save(update_fields=["metadata", "updated_at"])
    author_names = [name for entry in author_entries for name in (entry["name"], entry["name_en"], entry["name_fa"]) if name]
    title_match = Q(title__iexact=title)
    if title_en:
        title_match |= Q(title_en__iexact=title_en)
    if title_fa:
        title_match |= Q(title_fa__iexact=title_fa)
    duplicates = []
    if title and author_names:
        duplicates = list(Book.objects.filter(
            title_match,
            authors__name__in=author_names,
        ).distinct().values("id", "title")[:5])
    return Response({"session": _session_payload(session), "possible_duplicates": duplicates})

@api_view(["POST"])
@permission_classes([IsAdministrator])
def authorize_book_asset_upload(request, pk):
    session = _owned_session(request, pk)
    if session.expires_at <= timezone.now() or session.status != BookUploadSession.Status.VERIFIED:
        return Response({"detail": "Verify the PDF before uploading book assets."}, status=409)

    kind = str(request.data.get("kind", "")).strip()
    filename = PurePosixPath(str(request.data.get("filename", "")).replace("\\", "/")).name
    content_type = str(request.data.get("content_type", "")).strip().lower()
    if kind not in {BookAsset.Kind.COVER, BookAsset.Kind.RIGHTS_EVIDENCE}:
        return Response({"detail": "Choose a valid asset type."}, status=400)
    allowed_types = BOOK_IMAGE_TYPES if kind == BookAsset.Kind.COVER else BOOK_EVIDENCE_TYPES
    if content_type not in allowed_types:
        return Response({"detail": "Unsupported file type for this asset."}, status=400)
    if not filename or len(filename) > 255:
        return Response({"detail": "A valid filename is required."}, status=400)
    try:
        size = int(request.data.get("size_bytes"))
    except (TypeError, ValueError):
        return Response({"detail": "A valid file size is required."}, status=400)
    if not 0 < size <= MAX_ASSET_BYTES:
        return Response({"detail": "Book images and evidence files must be 1 byte to 10 MB."}, status=400)
    if kind == BookAsset.Kind.COVER and session.assets.filter(kind=BookAsset.Kind.COVER, status=BookAsset.Status.VERIFIED).exists():
        return Response({"detail": "A cover image is already attached to this upload session."}, status=409)
    if kind == BookAsset.Kind.COVER and session.assets.filter(kind=BookAsset.Kind.COVER).count() >= 3:
        return Response({"detail": "A maximum of three cover upload attempts is allowed per session."}, status=409)
    if kind == BookAsset.Kind.RIGHTS_EVIDENCE and session.assets.filter(kind=BookAsset.Kind.RIGHTS_EVIDENCE, status__in=[BookAsset.Status.UPLOADING, BookAsset.Status.VERIFIED]).count() >= 5:
        return Response({"detail": "A maximum of five rights-evidence files is allowed."}, status=409)

    key = asset_storage_key(filename, kind)
    asset = BookAsset.objects.create(
        session=session,
        uploaded_by=request.user,
        storage_key=key,
        original_filename=filename,
        content_type=content_type,
        size_bytes=size,
        kind=kind,
        status=BookAsset.Status.UPLOADING,
    )
    try:
        url = asset_upload_url(key, content_type)
    except (ImproperlyConfigured, BotoCoreError, ClientError):
        asset.delete()
        return Response({"detail": "Private object storage is temporarily unavailable."}, status=503)
    return Response({
        "public_id": str(asset.public_id),
        "upload_url": url,
        "expires_in": 900,
        "kind": kind,
    }, status=201)


@api_view(["POST"])
@permission_classes([IsAdministrator])
def verify_book_asset_upload(request, pk, public_id):
    session = _owned_session(request, pk)
    if session.expires_at <= timezone.now() or session.status != BookUploadSession.Status.VERIFIED:
        return Response({"detail": "This upload session is expired or not ready for assets."}, status=409)
    asset = get_object_or_404(
        BookAsset,
        session=session,
        public_id=public_id,
        uploaded_by=request.user,
    )
    try:
        metadata = head_object(asset.storage_key)
        signature = asset_signature(asset.storage_key)
        stored_size = metadata.get("ContentLength", 0)
        signature_valid = (
            signature.startswith(b"%PDF-")
            if asset.content_type == "application/pdf"
            else image_signature_matches(asset.content_type, signature)
        )
        if (
            not asset_key_is_valid(asset.storage_key)
            or metadata.get("ContentType") != asset.content_type
            or stored_size != asset.size_bytes
            or not 0 < stored_size <= MAX_ASSET_BYTES
            or not signature_valid
        ):
            raise ValueError("The uploaded asset failed type, signature, or size validation.")
        checksum = sha256_object(asset.storage_key)
    except ValueError as exc:
        asset.status = BookAsset.Status.FAILED
        asset.failure_reason = str(exc)
        asset.save(update_fields=["status", "failure_reason"])
        return Response({"detail": str(exc)}, status=400)
    except (ClientError, BotoCoreError):
        return Response({"detail": "Uploaded asset could not be read from private storage."}, status=400)
    except ImproperlyConfigured:
        return Response({"detail": "Private object storage is not configured."}, status=503)

    asset.status = BookAsset.Status.VERIFIED
    asset.sha256 = checksum
    asset.verified_at = timezone.now()
    asset.failure_reason = ""
    asset.save(update_fields=["status", "sha256", "verified_at", "failure_reason"])
    audit(request, "verify_book_asset", asset, {"kind": asset.kind, "sha256": checksum})
    return Response({
        "public_id": str(asset.public_id),
        "kind": asset.kind,
        "filename": asset.original_filename,
        "status": asset.status,
        "content_type": asset.content_type,
        "size_bytes": asset.size_bytes,
        "sha256": checksum,
        "url": f"/api/books/media/{asset.public_id}/" if asset.kind == BookAsset.Kind.COVER else "",
    })


@api_view(["GET"])
@permission_classes([IsSuperAdministrator])
def admin_book_asset_download(request, public_id):
    asset = get_object_or_404(
        BookAsset,
        public_id=public_id,
        kind=BookAsset.Kind.RIGHTS_EVIDENCE,
        status=BookAsset.Status.VERIFIED,
        book__isnull=False,
    )
    try:
        return redirect(asset_download_url(asset.storage_key, asset.content_type))
    except (ClientError, BotoCoreError, ImproperlyConfigured):
        return Response({"detail": "Evidence file is temporarily unavailable."}, status=503)


@api_view(["GET"])
@permission_classes([AllowAny])
def book_cover_media(request, public_id):
    asset = get_object_or_404(
        BookAsset.objects.select_related("book"),
        public_id=public_id,
        kind=BookAsset.Kind.COVER,
        status=BookAsset.Status.VERIFIED,
        book__isnull=False,
    )
    book = asset.book
    user = request.user
    can_preview_private = (
        user.is_authenticated and user.is_active and not user.is_suspended
        and (user.is_superuser or user.role in {User.Role.SUPER_ADMIN, User.Role.ADMIN})
    )
    if not book.is_published and not can_preview_private:
        return Response(status=404)
    try:
        return redirect(asset_download_url(asset.storage_key, asset.content_type))
    except (ClientError, BotoCoreError, ImproperlyConfigured):
        return Response({"detail": "Book cover is temporarily unavailable."}, status=503)


@api_view(["PATCH"])
@permission_classes([IsAdministrator])
def update_unpublished_book_metadata(request, pk):
    book = get_object_or_404(Book, pk=pk)
    is_super_admin = request.user.is_superuser or request.user.role == User.Role.SUPER_ADMIN
    # Editing an already-published or approved record is a rights-sensitive
    # operation. Only Super Admin may do it; the edit automatically unpublishes
    # the book and returns it to pending review while keeping its verified PDF.
    if (book.is_published or book.rights_review_status == Book.ReviewStatus.APPROVED) and not is_super_admin:
        return Response({"detail": "Only a Super Administrator may edit a published or rights-approved book."}, status=403)

    title_en = str(request.data.get("title_en", book.title_en)).strip()
    title_fa = str(request.data.get("title_fa", book.title_fa)).strip()
    title = title_en or title_fa
    if not title or len(title_en) > 500 or len(title_fa) > 500:
        return Response({"detail": "At least one valid English or Persian title is required."}, status=400)

    language = request.data.get("language", book.language)
    if language not in {choice[0] for choice in Book.Language.choices}:
        return Response({"detail": "Choose a valid book language."}, status=400)
    original_language = str(request.data.get("original_language", book.original_language)).strip()
    if original_language and original_language not in {choice[0] for choice in Book.Language.choices}:
        return Response({"detail": "Choose a valid original language."}, status=400)

    def names_list(value):
        if isinstance(value, str):
            return [item.strip() for item in value.replace("،", ",").split(",")] if value.strip() else []
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            return [item.strip() for item in value]
        raise ValueError("Author names must be comma-separated text or a list.")

    try:
        existing_authors = list(book.authors.all())
        authors_en = names_list(request.data.get("authors_en", [a.name_en or "" for a in existing_authors]))
        authors_fa = names_list(request.data.get("authors_fa", [a.name_fa or "" for a in existing_authors]))
        category_ids = request.data.get("category_ids", list(book.categories.values_list("id", flat=True)))
        if not isinstance(category_ids, list) or any(not str(value).isdigit() for value in category_ids):
            raise ValueError("Choose valid categories.")
        category_ids = [int(value) for value in category_ids]
        if Category.objects.filter(pk__in=category_ids).count() != len(set(category_ids)):
            raise ValueError("One or more categories do not exist.")
        year = request.data.get("publication_year", book.publication_year)
        year = int(year) if year not in (None, "") else None
        if year is not None and not 1000 <= year <= timezone.now().year + 1:
            raise ValueError("Publication year is outside the accepted range.")
        page_count = request.data.get("page_count", book.page_count)
        page_count = int(page_count) if page_count not in (None, "") else None
        if page_count is not None and not 1 <= page_count <= 1000000:
            raise ValueError("Page count is outside the accepted range.")
        isbn10 = str(request.data.get("isbn10", book.isbn10)).replace("-", "").replace(" ", "").upper()
        isbn13 = str(request.data.get("isbn13", book.isbn13)).replace("-", "").replace(" ", "")
        if isbn10 and not _valid_isbn10(isbn10):
            raise ValueError("ISBN-10 check digit is invalid.")
        if isbn13 and not _valid_isbn13(isbn13):
            raise ValueError("ISBN-13 check digit is invalid.")
    except (TypeError, ValueError) as exc:
        return Response({"detail": str(exc)}, status=400)

    author_count = max(len(authors_en), len(authors_fa))
    if not author_count or author_count > 20 or any(len(name) > 255 for name in authors_en + authors_fa):
        return Response({"detail": "Add between 1 and 20 valid authors."}, status=400)
    if not any((authors_en[index] if index < len(authors_en) else "") or (authors_fa[index] if index < len(authors_fa) else "") for index in range(author_count)):
        return Response({"detail": "At least one author name is required."}, status=400)

    def text_value(field, limit):
        return str(request.data.get(field, getattr(book, field, ""))).strip()[:limit]

    cover_url = text_value("cover_image_url", 1000)
    evidence_url = text_value("rights_evidence_url", 1000)
    for value, label in ((cover_url, "cover image"), (evidence_url, "rights evidence")):
        if value and not (label == "cover image" and value == book.cover_image_url and value.startswith("/api/books/media/")):
            try:
                URLValidator()(value)
            except ValidationError:
                return Response({"detail": f"Enter a valid {label} URL."}, status=400)

    distribution_permission = request.data.get("distribution_permission", book.distribution_permission)
    if distribution_permission not in {choice[0] for choice in Book.DistributionPermission.choices}:
        return Response({"detail": "Choose a valid distribution-permission status."}, status=400)

    with transaction.atomic():
        book.title = title
        book.title_en = title_en
        book.title_fa = title_fa
        book.original_title = text_value("original_title", 500)
        book.original_language = original_language
        book.language = language
        book.description = text_value("description", 20000)
        book.short_description = text_value("short_description", 1000)
        book.publication_year = year
        book.publisher = text_value("publisher", 255)
        book.edition = text_value("edition", 120)
        book.isbn10 = isbn10
        book.isbn13 = isbn13
        book.page_count = page_count
        keywords = request.data.get("keywords", book.keywords)
        if isinstance(keywords, str):
            keywords = [item.strip() for item in keywords.replace("،", ",").split(",") if item.strip()]
        if not isinstance(keywords, list) or any(not isinstance(item, str) for item in keywords):
            return Response({"detail": "Keywords must be a list or comma-separated text."}, status=400)
        book.keywords = [item.strip()[:60] for item in keywords if item.strip()][:30]
        book.cover_image_url = cover_url
        book.source_of_pdf = text_value("source_of_pdf", 500)
        book.rights_holder = text_value("rights_holder", 500)
        book.permission_source = text_value("permission_source", 500)
        book.rights_evidence_url = evidence_url
        book.license_name = text_value("license_name", 255)
        book.distribution_permission = distribution_permission

        base_slug = slugify(title_en or title_fa, allow_unicode=True)[:520] or f"book-{uuid4().hex[:12]}"
        candidate = base_slug
        suffix = 2
        while Book.objects.filter(slug=candidate).exclude(pk=book.pk).exists():
            candidate = f"{base_slug[:510]}-{suffix}"
            suffix += 1
        book.slug = candidate
        if book.is_published or book.rights_review_status in {
            Book.ReviewStatus.APPROVED,
            Book.ReviewStatus.NEEDS_INFORMATION,
            Book.ReviewStatus.REJECTED,
        }:
            book.is_published = False
            book.is_readable = False
            book.is_downloadable = False
            book.published_by = None
            book.published_at = None
            book.rights_review_status = Book.ReviewStatus.PENDING
            book.rights_status = Book.RightsStatus.UNKNOWN
            book.reviewed_by = None
            book.reviewed_at = None
        book.save()

        authors = []
        for index in range(author_count):
            name_en = authors_en[index] if index < len(authors_en) else ""
            name_fa = authors_fa[index] if index < len(authors_fa) else ""
            canonical = name_en or name_fa
            author_match = Q(name__iexact=canonical)
            if name_en:
                author_match |= Q(name_en__iexact=name_en)
            if name_fa:
                author_match |= Q(name_fa__iexact=name_fa)
            author = Author.objects.filter(author_match).first()
            if author:
                changed = []
                if name_en and author.name_en != name_en:
                    author.name_en = name_en
                    changed.append("name_en")
                if name_fa and author.name_fa != name_fa:
                    author.name_fa = name_fa
                    changed.append("name_fa")
                if changed:
                    author.save(update_fields=changed + ["updated_at"])
            else:
                author_slug = slugify(canonical, allow_unicode=True)[:280] or f"author-{uuid4().hex[:10]}"
                candidate_author_slug = author_slug
                suffix = 2
                while Author.objects.filter(slug=candidate_author_slug).exists():
                    candidate_author_slug = f"{author_slug[:270]}-{suffix}"
                    suffix += 1
                author = Author.objects.create(
                    name=canonical, name_en=name_en, name_fa=name_fa, slug=candidate_author_slug
                )
            authors.append(author)
        book.authors.set(authors)
        book.categories.set(category_ids)

    audit(request, "update_unpublished_book_metadata", book, {
        "title_en": book.title_en,
        "title_fa": book.title_fa,
        "rights_review_status": book.rights_review_status,
    })
    return Response({
        "id": book.id,
        "title": book.title,
        "title_en": book.title_en,
        "title_fa": book.title_fa,
        "slug": book.slug,
        "rights_review_status": book.rights_review_status,
    })


@api_view(["POST"])
@permission_classes([IsAdministrator])
def finalize_book_upload_session(request, pk):
    with transaction.atomic():
        session = _owned_session(request, pk, lock=True)
        if session.status == BookUploadSession.Status.FINALIZED and session.finalized_book_id:
            return Response({"book_id": session.finalized_book_id, "status": "finalized"})
        if session.expires_at <= timezone.now() or session.status != BookUploadSession.Status.VERIFIED:
            return Response({"detail": "Verify the PDF before finishing this book."}, status=409)
        metadata = session.metadata
        title = str(metadata.get("title", "")).strip() or str(metadata.get("title_en", "")).strip() or str(metadata.get("title_fa", "")).strip()
        author_entries = metadata.get("authors", [])
        if not title or not author_entries or not metadata.get("language"):
            return Response({"detail": "A title, at least one author, and a language are required.", "field_errors": {"title_en": ["A book title is required."], "authors_en": ["At least one author is required."], "language": ["Choose a book language."]}, "solution": "Return to book details and complete the highlighted title, author, and language fields."}, status=400)
        # Older saved sessions stored authors as plain strings. Normalize them
        # here so an in-progress upload created before this release can finish.
        normalized_authors = []
        for entry in author_entries:
            if isinstance(entry, str):
                name = entry.strip()
                normalized = {"name": name, "name_en": "", "name_fa": ""}
            elif isinstance(entry, dict):
                name_en = str(entry.get("name_en", "")).strip()
                name_fa = str(entry.get("name_fa", "")).strip()
                name = str(entry.get("name", "")).strip() or name_en or name_fa
                normalized = {"name": name, "name_en": name_en, "name_fa": name_fa}
            else:
                return Response({"detail": "Saved author information is invalid. Please review the author fields."}, status=400)
            if name:
                normalized_authors.append(normalized)
        if not normalized_authors:
            return _field_error("authors_en", "At least one author name is required.", "Enter an author name in English or Persian before finishing.")
        base_slug = slugify(metadata.get("title_en") or metadata.get("title_fa") or title, allow_unicode=True)[:520] or f"book-{uuid4().hex[:12]}"
        slug = base_slug
        suffix = 2
        while Book.objects.filter(slug=slug).exists():
            slug = f"{base_slug[:520-len(str(suffix))-1]}-{suffix}"
            suffix += 1
        book = Book.objects.create(
            title=title,
            title_en=str(metadata.get("title_en", "")).strip(),
            title_fa=str(metadata.get("title_fa", "")).strip(),
            original_title=str(metadata.get("original_title", "")).strip(),
            original_language=str(metadata.get("original_language", "")).strip(),
            slug=slug,
            description=metadata.get("description", ""),
            short_description=metadata.get("short_description", ""),
            language=metadata["language"],
            publication_year=metadata.get("publication_year"),
            publisher=metadata.get("publisher", ""),
            edition=metadata.get("edition", ""),
            isbn10=metadata.get("isbn10", ""),
            isbn13=metadata.get("isbn13", ""),
            page_count=metadata.get("page_count"),
            keywords=metadata.get("keywords", []),
            cover_image_url=metadata.get("cover_image_url", ""),
            source_of_pdf=metadata.get("source_of_pdf", ""),
            rights_holder=metadata.get("rights_holder", ""),
            permission_source=metadata.get("permission_source", ""),
            distribution_permission=metadata.get("distribution_permission", Book.DistributionPermission.UNKNOWN),
            rights_evidence_url=metadata.get("rights_evidence_url", ""),
            license_name=metadata.get("license_name", ""),
            uploaded_by=request.user,
            file_format="PDF",
            file_size_bytes=session.size_bytes,
            rights_status=Book.RightsStatus.UNKNOWN,
            rights_review_status=Book.ReviewStatus.PENDING,
            is_published=False,
            is_readable=False,
            is_downloadable=False,
        )
        for entry in normalized_authors:
            name = entry["name"]
            name_en = entry["name_en"]
            name_fa = entry["name_fa"]
            author_match = Q(name__iexact=name)
            if name_en:
                author_match |= Q(name_en__iexact=name_en)
            if name_fa:
                author_match |= Q(name_fa__iexact=name_fa)
            existing = Author.objects.filter(author_match).first()
            if existing:
                author = existing
                changed = []
                if name_en and not author.name_en:
                    author.name_en = name_en
                    changed.append("name_en")
                if name_fa and not author.name_fa:
                    author.name_fa = name_fa
                    changed.append("name_fa")
                if changed:
                    author.save(update_fields=changed + ["updated_at"])
            else:
                author_slug = slugify(name, allow_unicode=True)[:280] or f"author-{uuid4().hex[:10]}"
                candidate = author_slug
                index = 2
                while Author.objects.filter(slug=candidate).exists():
                    candidate = f"{author_slug[:270]}-{index}"
                    index += 1
                author = Author.objects.create(name=name, name_en=name_en, name_fa=name_fa, slug=candidate)
            book.authors.add(author)
        category_ids = metadata.get("category_ids", [])
        if category_ids:
            book.categories.set(Category.objects.filter(pk__in=category_ids))
        BookFile.objects.create(
            book=book,
            storage_key=session.storage_key,
            original_filename=session.original_filename,
            content_type="application/pdf",
            size_bytes=session.size_bytes,
            sha256=session.sha256,
            status=BookFile.UploadStatus.VERIFIED,
            verified_at=session.verified_at,
        )
        verified_assets = list(session.assets.filter(status=BookAsset.Status.VERIFIED))
        cover_asset = next((asset for asset in verified_assets if asset.kind == BookAsset.Kind.COVER), None)
        for asset in verified_assets:
            asset.book = book
            asset.session = None
            asset.save(update_fields=["book", "session"])
        # Failed or interrupted optional uploads must not become permanent
        # orphaned objects after their parent upload session is finalized.
        for asset in session.assets.exclude(status=BookAsset.Status.VERIFIED):
            PendingStorageDeletion.objects.get_or_create(storage_key=asset.storage_key)
            asset.delete()
        if cover_asset:
            book.cover_image_key = cover_asset.storage_key
            book.cover_image_url = f"/api/books/media/{cover_asset.public_id}/"
            book.save(update_fields=["cover_image_key", "cover_image_url", "updated_at"])
        session.finalized_book = book
        session.status = BookUploadSession.Status.FINALIZED
        session.save(update_fields=["finalized_book", "status", "updated_at"])
        audit(request, "finalize_book_upload_session", book, {"upload_session_id": session.pk})
    return Response({"book_id": book.pk, "status": "pending_rights_review"}, status=201)


@api_view(["POST"])
@permission_classes([IsEditorOrAdministrator])
def authorize_upload(request):
    filename = request.data.get("filename", "")
    size = request.data.get("size_bytes")
    if not filename.lower().endswith(".pdf"):
        return Response({"detail": "Only PDF files are allowed."}, status=400)
    try:
        size = int(size)
    except (TypeError, ValueError):
        return Response({"detail": "size_bytes is required."}, status=400)
    if not 0 < size <= MAX_FILE_BYTES:
        return Response({"detail": "File size must be between 1 byte and 100 MB."}, status=400)
    book = get_object_or_404(Book, pk=request.data.get("book_id"))
    if hasattr(book, "file"):
        return Response({"detail": "This book already has a file record."}, status=409)
    item = BookFile.objects.create(book=book, storage_key=storage_key(filename), original_filename=filename, size_bytes=size, status=BookFile.UploadStatus.UPLOADING)
    try:
        url = upload_url(item.storage_key)
    except ImproperlyConfigured as exc:
        item.delete()
        return Response({"detail": str(exc)}, status=503)
    audit(request, "authorize_upload", item, {"book_id": book.pk})
    return Response({"file": BookFileSerializer(item).data, "upload_url": url, "expires_in": 900}, status=201)


@api_view(["POST"])
@permission_classes([IsEditorOrAdministrator])
def verify_upload(request, pk):
    item = get_object_or_404(BookFile, pk=pk)
    try:
        metadata = head_object(item.storage_key)
        signature = pdf_signature(item.storage_key)
    except (ClientError, BotoCoreError):
        item.status = BookFile.UploadStatus.FAILED
        item.failure_reason = "Object could not be read from private storage."
        item.save(update_fields=["status", "failure_reason"])
        return Response(BookFileSerializer(item).data, status=400)
    except ImproperlyConfigured:
        return Response({"detail": "Private object storage is not configured."}, status=503)

    stored_size = metadata.get("ContentLength", 0)
    if (
        metadata.get("ContentType") != "application/pdf"
        or not 0 < stored_size <= MAX_FILE_BYTES
        or stored_size != item.size_bytes
        or not signature.startswith(b"%PDF-")
    ):
        item.status = BookFile.UploadStatus.FAILED
        item.failure_reason = "Storage object failed PDF type, signature, or size validation."
        item.save(update_fields=["status", "failure_reason"])
        return Response(BookFileSerializer(item).data, status=400)

    try:
        checksum = sha256_object(item.storage_key)
    except (ClientError, BotoCoreError):
        item.status = BookFile.UploadStatus.FAILED
        item.failure_reason = "PDF checksum could not be calculated from storage."
        item.save(update_fields=["status", "failure_reason"])
        return Response(BookFileSerializer(item).data, status=400)

    item.status = BookFile.UploadStatus.VERIFIED
    item.size_bytes = stored_size
    item.sha256 = checksum
    item.verified_at = timezone.now()
    item.failure_reason = ""
    item.save(
        update_fields=[
            "status",
            "size_bytes",
            "sha256",
            "verified_at",
            "failure_reason",
        ]
    )
    audit(request, "verify_upload", item)
    return Response(BookFileSerializer(item).data)


@api_view(["POST"])
@permission_classes([IsEditorOrAdministrator])
def import_csv(request):
    source = request.data.get("csv", "")
    filename = request.data.get("filename", "metadata.csv")
    if not isinstance(source, str) or len(source) > 2_000_000:
        return Response({"detail": "CSV data is required and must be below 2 MB."}, status=400)
    reader = csv.DictReader(io.StringIO(source))
    required = {"filename", "title", "author", "language"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        return Response({"detail": "CSV headers must include filename, title, author, and language."}, status=400)
    batch = BulkImport.objects.create(created_by=request.user, source_filename=filename)
    summary = {"ready": 0, "invalid": 0, "duplicate": 0}
    for row_number, row in enumerate(reader, start=2):
        normalized = {key: (value or "").strip() for key, value in row.items()}
        error = ""
        item_status = BulkImportItem.Status.READY
        if not normalized["filename"].lower().endswith(".pdf") or not all(normalized[key] for key in required):
            item_status, error = BulkImportItem.Status.INVALID, "Missing required metadata or PDF filename."
        elif Book.objects.filter(title__iexact=normalized["title"], authors__name__iexact=normalized["author"]).exists():
            item_status, error = BulkImportItem.Status.DUPLICATE, "A book with the same title and author already exists."
        summary[item_status] = summary.get(item_status, 0) + 1
        BulkImportItem.objects.create(bulk_import=batch, row_number=row_number, filename=normalized["filename"], metadata=normalized, status=item_status, error_message=error)
    batch.status = BulkImport.Status.VALIDATED
    batch.summary = summary
    batch.save(update_fields=["status", "summary"])
    audit(request, "validate_bulk_csv", batch, summary)
    return Response(BulkImportSerializer(batch).data, status=201)


@api_view(["POST"])
@permission_classes([IsEditorOrAdministrator])
def create_import_book(request, pk):
    item = get_object_or_404(BulkImportItem, pk=pk, status=BulkImportItem.Status.READY)
    data = item.metadata
    with transaction.atomic():
        author, _ = Author.objects.get_or_create(name=data["author"], defaults={"slug": slugify(data["author"], allow_unicode=True)})
        book = Book.objects.create(title=data["title"], language=data["language"], description=data.get("description", ""), rights_status=Book.RightsStatus.UNKNOWN, rights_review_status=Book.ReviewStatus.PENDING, is_published=False)
        book.authors.add(author)
        item.book = book
        item.status = BulkImportItem.Status.PENDING
        item.save(update_fields=["book", "status"])
    audit(request, "create_import_book", book, {"import_item": item.pk})
    return Response({"book_id": book.pk, "import_item": item.pk}, status=201)


@api_view(["GET", "PATCH"])
@permission_classes([IsSuperAdministrator])
def rights_review(request):
    if request.method == "GET":
        books = Book.objects.filter(
            rights_review_status__in=[Book.ReviewStatus.PENDING, Book.ReviewStatus.NEEDS_INFORMATION]
        ).prefetch_related("authors").order_by("created_at")
        return Response([{
            "id": book.id,
            "title": book.title,
            "title_en": book.title_en,
            "title_fa": book.title_fa,
            "authors": [{
                "name": author.name,
                "name_en": author.name_en,
                "name_fa": author.name_fa,
            } for author in book.authors.all()],
            "language": book.language,
            "publication_year": book.publication_year,
            "publisher": book.publisher,
            "source_of_pdf": book.source_of_pdf,
            "rights_holder": book.rights_holder,
            "rights_status": book.rights_status,
            "distribution_permission": book.distribution_permission,
            "license_name": book.license_name,
            "permission_source": book.permission_source,
            "rights_evidence_url": book.rights_evidence_url,
            "rights_review_notes": book.rights_review_notes,
            "evidence_files": [{
                "public_id": str(asset.public_id),
                "filename": asset.original_filename,
                "content_type": asset.content_type,
                "size_bytes": asset.size_bytes,
                "sha256": asset.sha256,
                "download_url": f"/api/admin/book-assets/{asset.public_id}/download/",
            } for asset in book.assets.filter(kind=BookAsset.Kind.RIGHTS_EVIDENCE, status=BookAsset.Status.VERIFIED)],
            "rights_review_status": book.rights_review_status,
            "has_verified_file": hasattr(book, "file") and book.file.status == BookFile.UploadStatus.VERIFIED,
        } for book in books])

    book = get_object_or_404(Book, pk=request.data.get("book_id"))
    review_status = request.data.get("rights_review_status")
    rights_status = request.data.get("rights_status")
    distribution_permission = request.data.get("distribution_permission")
    decision_statuses = {
        Book.ReviewStatus.APPROVED,
        Book.ReviewStatus.REJECTED,
        Book.ReviewStatus.NEEDS_INFORMATION,
    }
    distributable_statuses = {
        Book.RightsStatus.PUBLIC_DOMAIN,
        Book.RightsStatus.OPEN_ACCESS,
        Book.RightsStatus.CREATIVE_COMMONS,
        Book.RightsStatus.PERMISSION_GRANTED,
    }
    if review_status not in decision_statuses:
        return Response({"detail": "Choose approve, reject, or needs more information."}, status=400)
    if rights_status not in {choice[0] for choice in Book.RightsStatus.choices}:
        return Response({"detail": "Choose a valid copyright status."}, status=400)
    if distribution_permission not in {choice[0] for choice in Book.DistributionPermission.choices}:
        return Response({"detail": "Choose a valid distribution-permission status."}, status=400)

    evidence_url = str(request.data.get("rights_evidence_url", book.rights_evidence_url)).strip()
    permission_source = str(request.data.get("permission_source", book.permission_source)).strip()
    license_name = str(request.data.get("license_name", book.license_name)).strip()[:255]
    if evidence_url:
        try:
            URLValidator()(evidence_url)
        except ValidationError:
            return _field_error("rights_evidence_url", "Enter a valid rights-evidence URL.", "Paste the complete source address beginning with https://, or correct the URL before saving the review.")
        if Book.objects.filter(rights_evidence_url__iexact=evidence_url).exclude(pk=book.pk).exists():
            return _field_error(
                "rights_evidence_url",
                "This rights-evidence URL is already registered on another book.",
                "Check that you selected the correct book-specific evidence page. If the source is intentionally shared, attach a separate evidence file or a page that clearly identifies this book.",
            )
    if review_status == Book.ReviewStatus.APPROVED:
        if rights_status not in distributable_statuses:
            return Response({"detail": "Restricted or unknown rights cannot be approved for distribution."}, status=400)
        if not hasattr(book, "file") or book.file.status != BookFile.UploadStatus.VERIFIED:
            return Response({"detail": "Approval requires a verified private PDF."}, status=400)
        if distribution_permission not in {
            Book.DistributionPermission.GRANTED,
            Book.DistributionPermission.NOT_REQUIRED,
        }:
            return Response({"detail": "Approval requires distribution permission to be granted or explicitly not required."}, status=400)
        if rights_status == Book.RightsStatus.PERMISSION_GRANTED and distribution_permission != Book.DistributionPermission.GRANTED:
            return Response({"detail": "Explicit rights-holder permission must be recorded as granted."}, status=400)
        has_verified_evidence_file = book.assets.filter(
            kind=BookAsset.Kind.RIGHTS_EVIDENCE,
            status=BookAsset.Status.VERIFIED,
        ).exists()
        if not evidence_url and not has_verified_evidence_file:
            return Response({"detail": "Provide a verified rights-evidence file or evidence URL before approval."}, status=400)
        if rights_status == Book.RightsStatus.CREATIVE_COMMONS and not license_name:
            return Response({"detail": "Specify the Creative Commons licence before approval."}, status=400)

    book.rights_review_status = review_status
    book.rights_status = rights_status
    book.distribution_permission = distribution_permission
    book.rights_evidence_url = evidence_url
    book.permission_source = permission_source
    book.license_name = license_name
    book.rights_review_notes = str(request.data.get("rights_review_notes", "")).strip()[:10000]
    book.reviewed_by = request.user
    book.reviewed_at = timezone.now()
    book.save()
    audit(request, "rights_review", book, {
        "status": review_status,
        "rights": rights_status,
        "distribution_permission": distribution_permission,
    })
    return Response({
        "id": book.id,
        "rights_review_status": book.rights_review_status,
        "reviewed_at": book.reviewed_at.isoformat(),
    })
