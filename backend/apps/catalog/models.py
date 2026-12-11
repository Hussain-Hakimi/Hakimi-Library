from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Author(TimeStampedModel):
    name = models.CharField(max_length=255, db_index=True)
    name_en = models.CharField(max_length=255, blank=True, db_index=True)
    name_fa = models.CharField(max_length=255, blank=True, db_index=True)
    slug = models.SlugField(max_length=280, unique=True, allow_unicode=True)
    biography = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Category(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    name_en = models.CharField(max_length=120, blank=True)
    name_fa = models.CharField(max_length=120, blank=True)
    slug = models.SlugField(max_length=140, unique=True, allow_unicode=True)
    description = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    description_fa = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Book(TimeStampedModel):
    class Language(models.TextChoices):
        DARI = "fa", "Persian / Dari"
        ENGLISH = "en", "English"
        ARABIC = "ar", "Arabic"
        MULTILINGUAL = "multi", "Multilingual"
        OTHER = "other", "Other"

    class RightsStatus(models.TextChoices):
        UNKNOWN = "unknown", "Unknown"
        PUBLIC_DOMAIN = "public_domain", "Public domain"
        OPEN_ACCESS = "open_access", "Open access"
        CREATIVE_COMMONS = "creative_commons", "Creative Commons"
        PERMISSION_GRANTED = "permission_granted", "Explicit permission granted"
        RESTRICTED = "restricted", "Restricted"

    class ReviewStatus(models.TextChoices):
        PENDING = "pending", "Pending review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        NEEDS_INFORMATION = "needs_information", "Needs more information"

    class DistributionPermission(models.TextChoices):
        UNKNOWN = "unknown", "Unknown"
        PENDING = "pending", "Pending"
        GRANTED = "granted", "Granted"
        NOT_GRANTED = "not_granted", "Not granted"
        NOT_REQUIRED = "not_required", "Not required"

    title = models.CharField(max_length=500, db_index=True)
    title_en = models.CharField(max_length=500, blank=True, db_index=True)
    title_fa = models.CharField(max_length=500, blank=True, db_index=True)
    original_title = models.CharField(max_length=500, blank=True)
    original_language = models.CharField(max_length=12, blank=True)
    slug = models.SlugField(max_length=540, unique=True, allow_unicode=True)
    description = models.TextField(blank=True)
    short_description = models.CharField(max_length=1000, blank=True)
    edition = models.CharField(max_length=120, blank=True)
    isbn10 = models.CharField(max_length=10, blank=True, db_index=True)
    isbn13 = models.CharField(max_length=13, blank=True, db_index=True)
    page_count = models.PositiveIntegerField(null=True, blank=True)
    keywords = models.JSONField(default=list, blank=True)
    authors = models.ManyToManyField(Author, related_name="books")
    categories = models.ManyToManyField(Category, related_name="books", blank=True)
    language = models.CharField(max_length=12, choices=Language.choices, default=Language.DARI, db_index=True)
    cover_image_url = models.CharField(max_length=1000, blank=True)
    cover_image_key = models.CharField(max_length=700, blank=True)
    publication_year = models.PositiveSmallIntegerField(null=True, blank=True)
    publisher = models.CharField(max_length=255, blank=True)
    source_of_pdf = models.CharField(max_length=500, blank=True)
    rights_holder = models.CharField(max_length=500, blank=True)
    permission_source = models.CharField(max_length=500, blank=True)
    distribution_permission = models.CharField(max_length=20, choices=DistributionPermission.choices, default=DistributionPermission.UNKNOWN, db_index=True)
    rights_review_notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="uploaded_books")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviewed_books")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="published_books")
    published_at = models.DateTimeField(null=True, blank=True)
    file_format = models.CharField(max_length=20, default="PDF")
    file_size_bytes = models.PositiveBigIntegerField(null=True, blank=True)
    rights_status = models.CharField(max_length=32, choices=RightsStatus.choices, default=RightsStatus.UNKNOWN, db_index=True)
    license_name = models.CharField(max_length=255, blank=True)
    rights_evidence_url = models.URLField(blank=True)
    rights_review_status = models.CharField(max_length=24, choices=ReviewStatus.choices, default=ReviewStatus.PENDING, db_index=True)
    is_published = models.BooleanField(default=False, db_index=True)
    is_readable = models.BooleanField(default=False)
    is_downloadable = models.BooleanField(default=False)
    view_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("is_published", "rights_review_status", "-created_at"), name="book_pub_review_date_idx"), models.Index(fields=("language", "title"), name="book_language_title_idx")]

    def clean(self):
        distributable = {self.RightsStatus.PUBLIC_DOMAIN, self.RightsStatus.OPEN_ACCESS, self.RightsStatus.CREATIVE_COMMONS, self.RightsStatus.PERMISSION_GRANTED}
        if self.is_published and (self.rights_review_status != self.ReviewStatus.APPROVED or self.rights_status not in distributable):
            raise ValidationError("A book can only be published after an approved distributable rights review.")
        was_already_published = bool(
            self.pk and Book.objects.filter(pk=self.pk, is_published=True).exists()
        )
        if self.is_published and not was_already_published and self.distribution_permission not in {
            self.DistributionPermission.GRANTED,
            self.DistributionPermission.NOT_REQUIRED,
        }:
            raise ValidationError("Distribution permission must be granted or explicitly not required before publication.")
        if (
            self.is_published
            and not was_already_published
            and self.rights_status == self.RightsStatus.PERMISSION_GRANTED
            and self.distribution_permission != self.DistributionPermission.GRANTED
        ):
            raise ValidationError("Explicit rights-holder permission must be recorded as granted.")
        if self.is_published:
            from apps.ingestion.models import BookFile
            if not hasattr(self, "file") or self.file.status != BookFile.UploadStatus.VERIFIED:
                raise ValidationError("A book can only be published after its private PDF file is verified.")
        if self.cover_image_key:
            from apps.ingestion.models import BookAsset
            if not self.pk or not self.assets.filter(
                storage_key=self.cover_image_key,
                kind=BookAsset.Kind.COVER,
                status=BookAsset.Status.VERIFIED,
            ).exists():
                raise ValidationError("A book cover must be verified in private storage before it can be attached.")
        if (self.is_readable or self.is_downloadable) and not self.is_published:
            raise ValidationError("Reading or downloading cannot be enabled for an unpublished book.")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title_en or self.title_fa or self.title, allow_unicode=True)
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
