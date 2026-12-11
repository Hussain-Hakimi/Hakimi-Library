import csv
import hashlib
import io
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from apps.accounts.permissions import IsEditorOrAdministrator, IsModeratorOrAdministrator
from apps.audit.models import AuditLog
from apps.catalog.models import Author, Book
from .models import BookFile, BulkImport, BulkImportItem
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
