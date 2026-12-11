import csv
import hashlib
import io
from datetime import timedelta
from uuid import uuid4
from pathlib import PurePosixPath
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from apps.accounts.permissions import IsAdministrator, IsEditorOrAdministrator, IsModeratorOrAdministrator
from apps.audit.models import AuditLog
from apps.catalog.models import Author, Book, Category
from .models import BookFile, BookUploadSession, BulkImport, BulkImportItem
from .serializers import BookFileSerializer, BulkImportSerializer
from botocore.exceptions import BotoCoreError, ClientError
from .storage import (
    delete_object,
    head_object,
    pdf_signature,
    sha256_object,
    storage_key,
    upload_url,
)

MAX_FILE_BYTES = 100 * 1024 * 1024


def audit(request, action, target, detail=None):
    AuditLog.objects.create(actor=request.user, action=action, target_type=target.__class__.__name__, target_id=str(target.pk), detail=detail or {})


BOOK_SESSION_TTL = timedelta(days=7)
BOOK_METADATA_FIELDS = {
    "title", "authors", "language", "category_ids", "description",
    "publication_year", "publisher", "cover_image_url",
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
    }


def _owned_session(request, pk, lock=False):
    queryset = BookUploadSession.objects
    if lock:
        queryset = queryset.select_for_update()
    return get_object_or_404(queryset, pk=pk, created_by=request.user)


@api_view(["POST"])
@permission_classes([IsAdministrator])
def create_book_upload_session(request):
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
    session.save(update_fields=["status", "sha256", "verified_at", "failure_reason", "updated_at"])
    audit(request, "verify_book_upload_session", session, {"sha256": checksum})
    return Response(_session_payload(session))


@api_view(["PATCH"])
@permission_classes([IsAdministrator])
def save_book_upload_metadata(request, pk):
    session = _owned_session(request, pk)
    if session.expires_at <= timezone.now() or session.status == BookUploadSession.Status.FINALIZED:
        return Response({"detail": "This upload session is expired or already finalized."}, status=409)
    incoming = {key: request.data[key] for key in BOOK_METADATA_FIELDS if key in request.data}
    metadata = {**session.metadata, **incoming}
    title = str(metadata.get("title", "")).strip()
    authors = metadata.get("authors", [])
    if not isinstance(authors, list) or any(not isinstance(name, str) for name in authors):
        return Response({"detail": "Authors must be supplied as a list of names."}, status=400)
    metadata["title"] = title
    metadata["authors"] = [name.strip() for name in authors if name.strip()][:20]
    if any(len(name) > 255 for name in metadata["authors"]):
        return Response({"detail": "Each author name must be 255 characters or fewer."}, status=400)
    if len(title) > 500 or len(str(metadata.get("description", ""))) > 20000:
        return Response({"detail": "Book metadata exceeds the allowed length."}, status=400)
    if metadata.get("language") not in {choice[0] for choice in Book.Language.choices}:
        return Response({"detail": "Choose a valid book language."}, status=400)
    try:
        year = metadata.get("publication_year")
        metadata["publication_year"] = int(year) if year not in (None, "") else None
        if metadata["publication_year"] is not None and not 1000 <= metadata["publication_year"] <= timezone.now().year + 1:
            raise ValueError
        category_ids = metadata.get("category_ids", [])
        if not isinstance(category_ids, list) or any(not str(value).isdigit() for value in category_ids):
            raise ValueError
        metadata["category_ids"] = [int(value) for value in category_ids]
        if Category.objects.filter(pk__in=metadata["category_ids"]).count() != len(set(metadata["category_ids"])):
            raise ValueError
    except (TypeError, ValueError):
        return Response({"detail": "Check the publication year and selected categories."}, status=400)
    metadata["publisher"] = str(metadata.get("publisher", "")).strip()[:255]
    metadata["description"] = str(metadata.get("description", "")).strip()
    metadata["cover_image_url"] = str(metadata.get("cover_image_url", "")).strip()
    if metadata["cover_image_url"]:
        try:
            URLValidator()(metadata["cover_image_url"])
        except ValidationError:
            return Response({"detail": "Enter a valid cover image URL."}, status=400)
    session.metadata = metadata
    session.save(update_fields=["metadata", "updated_at"])
    duplicates = []
    if title and metadata["authors"]:
        duplicates = list(Book.objects.filter(title__iexact=title, authors__name__in=metadata["authors"]).distinct().values("id", "title")[:5])
    return Response({"session": _session_payload(session), "possible_duplicates": duplicates})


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
        title = str(metadata.get("title", "")).strip()
        author_names = metadata.get("authors", [])
        if not title or not author_names or not metadata.get("language"):
            return Response({"detail": "A title, at least one author, and a language are required."}, status=400)
        base_slug = slugify(title, allow_unicode=True)[:520] or f"book-{uuid4().hex[:12]}"
        slug = base_slug
        suffix = 2
        while Book.objects.filter(slug=slug).exists():
            slug = f"{base_slug[:520-len(str(suffix))-1]}-{suffix}"
            suffix += 1
        book = Book.objects.create(
            title=title,
            slug=slug,
            description=metadata.get("description", ""),
            language=metadata["language"],
            publication_year=metadata.get("publication_year"),
            publisher=metadata.get("publisher", ""),
            cover_image_url=metadata.get("cover_image_url", ""),
            file_format="PDF",
            file_size_bytes=session.size_bytes,
            rights_status=Book.RightsStatus.UNKNOWN,
            rights_review_status=Book.ReviewStatus.PENDING,
            is_published=False,
            is_readable=False,
            is_downloadable=False,
        )
        for name in author_names:
            author_slug = slugify(name, allow_unicode=True)[:280] or f"author-{uuid4().hex[:10]}"
            candidate = author_slug
            index = 2
            while Author.objects.filter(slug=candidate).exclude(name=name).exists():
                candidate = f"{author_slug[:270]}-{index}"
                index += 1
            author, _ = Author.objects.get_or_create(name=name, defaults={"slug": candidate})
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
@permission_classes([IsModeratorOrAdministrator])
def rights_review(request):
    if request.method == "GET":
        books = Book.objects.filter(rights_review_status=Book.ReviewStatus.PENDING).prefetch_related("authors")
        return Response([{"id": book.id, "title": book.title, "authors": [author.name for author in book.authors.all()], "rights_status": book.rights_status, "rights_evidence_url": book.rights_evidence_url, "has_verified_file": hasattr(book, "file") and book.file.status == BookFile.UploadStatus.VERIFIED} for book in books])
    book = get_object_or_404(Book, pk=request.data.get("book_id"))
    review_status = request.data.get("rights_review_status")
    rights_status = request.data.get("rights_status")
    approved_statuses = {Book.RightsStatus.PUBLIC_DOMAIN, Book.RightsStatus.OPEN_ACCESS, Book.RightsStatus.CREATIVE_COMMONS, Book.RightsStatus.PERMISSION_GRANTED}
    if review_status == Book.ReviewStatus.APPROVED and (rights_status not in approved_statuses or not hasattr(book, "file") or book.file.status != BookFile.UploadStatus.VERIFIED):
        return Response({"detail": "Approval requires a verified file and a distributable rights status."}, status=400)
    book.rights_review_status = review_status
    book.rights_status = rights_status
    book.rights_evidence_url = request.data.get("rights_evidence_url", book.rights_evidence_url)
    book.save()
    audit(request, "rights_review", book, {"status": review_status, "rights": rights_status})
    return Response({"id": book.id, "rights_review_status": book.rights_review_status})
