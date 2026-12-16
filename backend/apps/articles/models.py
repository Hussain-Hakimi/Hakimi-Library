from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class ArticleCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    name_en = models.CharField(max_length=120, blank=True)
    name_fa = models.CharField(max_length=120, blank=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    description_fa = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "article category"
        verbose_name_plural = "article categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ArticleTag(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True)

    class Meta:
        ordering = ("name",)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ArticleMedia(models.Model):
    class Purpose(models.TextChoices):
        COVER = "cover", "Cover"
        INLINE = "inline", "Inline image"

    article = models.ForeignKey(
        "articles.Article",
        on_delete=models.CASCADE,
        related_name="media",
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_article_media",
    )
    storage_key = models.CharField(max_length=700, unique=True)
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=30)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64, blank=True, db_index=True)
    purpose = models.CharField(max_length=12, choices=Purpose.choices)
    verified = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    public_id = models.UUIDField(default=uuid4, unique=True, editable=False)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("article", "verified"), name="article_media_status_idx")]

    def __str__(self):
        return self.original_filename


class PendingStorageDeletion(models.Model):
    """Durable outbox entry for an object that must be deleted from Tigris."""

    storage_key = models.CharField(max_length=700, unique=True)
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self):
        return self.storage_key


class Article(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    class Language(models.TextChoices):
        PERSIAN = "fa", "Persian / Dari"
        ENGLISH = "en", "English"

    title = models.CharField(max_length=500)
    slug = models.SlugField(max_length=540, unique=True)
    excerpt = models.TextField(max_length=1000, blank=True)
    content = models.JSONField(default=dict, blank=True)
    cover_image_key = models.CharField(max_length=700, blank=True)
    cover_image_url = models.CharField(max_length=1000, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="articles",
    )
    # Keep the original primary category FK for backward compatibility while
    # supporting multiple categories through the additive M2M relationship.
    category = models.ForeignKey(
        ArticleCategory,
        on_delete=models.PROTECT,
        related_name="articles",
    )
    categories = models.ManyToManyField(ArticleCategory, related_name="categorized_articles", blank=True)
    tags = models.ManyToManyField(ArticleTag, related_name="articles", blank=True)
    language = models.CharField(
        max_length=12,
        choices=Language.choices,
        default=Language.PERSIAN,
        db_index=True,
    )
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    featured = models.BooleanField(default=False, db_index=True)
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-published_at", "-created_at")
        indexes = [
            models.Index(
                fields=("status", "language", "-published_at"),
                name="article_pub_lang_date_idx",
            ),
            models.Index(
                fields=("status", "featured", "-published_at"),
                name="article_featured_date_idx",
            ),
        ]

    def clean(self):
        if self.status != self.Status.PUBLISHED:
            return
        image_references = []
        invalid_image = False

        def find_media_ids(value):
            nonlocal invalid_image
            if isinstance(value, dict):
                if value.get("type") == "image":
                    attrs = value.get("attrs")
                    if not isinstance(attrs, dict) or not attrs.get("media_id"):
                        invalid_image = True
                    else:
                        image_references.append(
                            (str(attrs["media_id"]), attrs.get("src", ""))
                        )
                for child in value.values():
                    find_media_ids(child)
            elif isinstance(value, list):
                for child in value:
                    find_media_ids(child)

        find_media_ids(self.content)
        if invalid_image:
            raise ValidationError(
                "Article images must use verified BargDanesh media."
            )
        image_ids = {media_id for media_id, _ in image_references}
        if image_ids and not self.pk:
            raise ValidationError("Save the article before attaching images.")
        media_by_id = (
            {
                str(item.public_id): item
                for item in self.media.filter(
                    public_id__in=image_ids,
                    purpose=ArticleMedia.Purpose.INLINE,
                    verified=True,
                )
            }
            if self.pk
            else {}
        )
        if any(
            media_id not in media_by_id
            or src != f"/api/articles/media/{media_id}/"
            for media_id, src in image_references
        ):
            raise ValidationError(
                "Verify all inline article images before publishing."
            )
        if self.cover_image_key and (
            not self.pk
            or not self.media.filter(
                storage_key=self.cover_image_key,
                purpose=ArticleMedia.Purpose.COVER,
                verified=True,
            ).exists()
        ):
            raise ValidationError("Verify the cover image before publishing.")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)
        if self.status == self.Status.PUBLISHED and self.published_at is None:
            self.published_at = timezone.now()
        if self.status != self.Status.PUBLISHED:
            self.published_at = None
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
