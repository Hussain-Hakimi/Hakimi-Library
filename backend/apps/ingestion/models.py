from uuid import uuid4

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.catalog.models import Book


class BookFile(models.Model):
    class UploadStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        UPLOADING = "uploading", "Uploading"
        VERIFIED = "verified", "Verified"
        FAILED = "failed", "Failed"

    book = models.OneToOneField(Book, on_delete=models.CASCADE, related_name="file")
    storage_key = models.CharField(max_length=700, unique=True)
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100, default="application/pdf")
    size_bytes = models.PositiveBigIntegerField(null=True, blank=True)
    sha256 = models.CharField(max_length=64, blank=True, db_index=True)
    status = models.CharField(max_length=16, choices=UploadStatus.choices, default=UploadStatus.PENDING, db_index=True)
    failure_reason = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=("status", "created_at"), name="file_status_created_idx")]


class BulkImport(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        VALIDATED = "validated", "Validated"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bulk_imports")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    source_filename = models.CharField(max_length=255)
    summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)


class BulkImportItem(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        READY = "ready", "Ready for upload"
        DUPLICATE = "duplicate", "Duplicate"
        INVALID = "invalid", "Invalid"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    bulk_import = models.ForeignKey(BulkImport, on_delete=models.CASCADE, related_name="items")
    row_number = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    filename = models.CharField(max_length=255)
    metadata = models.JSONField(default=dict)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    error_message = models.CharField(max_length=500, blank=True)
    book = models.ForeignKey(Book, null=True, blank=True, on_delete=models.SET_NULL, related_name="import_items")

    class Meta:
        constraints = [models.UniqueConstraint(fields=("bulk_import", "row_number"), name="unique_import_row")]


class BookUploadSession(models.Model):
    """Temporary, owner-scoped staging record for a PDF uploaded before its Book exists."""

    class Status(models.TextChoices):
        CREATED = "created", "Created"
        UPLOADING = "uploading", "Uploading"
        VERIFIED = "verified", "Verified"
        FINALIZED = "finalized", "Finalized"
        FAILED = "failed", "Failed"

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="book_upload_sessions",
    )
    storage_key = models.CharField(max_length=700, unique=True)
    original_filename = models.CharField(max_length=255)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.CREATED, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    failure_reason = models.CharField(max_length=500, blank=True)
    expires_at = models.DateTimeField(db_index=True)
    finalized_book = models.OneToOneField(
        Book, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="upload_session",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=("status", "expires_at"), name="book_session_expiry_idx")]


class BookAsset(models.Model):
    class Kind(models.TextChoices):
        COVER = "cover", "Cover image"
        RIGHTS_EVIDENCE = "rights_evidence", "Rights evidence"

    class Status(models.TextChoices):
        CREATED = "created", "Created"
        UPLOADING = "uploading", "Uploading"
        VERIFIED = "verified", "Verified"
        FAILED = "failed", "Failed"

    session = models.ForeignKey(
        BookUploadSession, null=True, blank=True,
        on_delete=models.CASCADE, related_name="assets",
    )
    book = models.ForeignKey(
        Book, null=True, blank=True,
        on_delete=models.CASCADE, related_name="assets",
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="uploaded_book_assets",
    )
    public_id = models.UUIDField(default=uuid4, unique=True, editable=False)
    storage_key = models.CharField(max_length=700, unique=True)
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64, blank=True, db_index=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, db_index=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.CREATED, db_index=True)
    failure_reason = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("session", "kind", "status"), name="book_asset_session_idx")]

    def __str__(self):
        return self.original_filename
