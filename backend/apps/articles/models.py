from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class ArticleCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)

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
    cover_image_url = models.URLField(blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="articles",
    )
    category = models.ForeignKey(
        ArticleCategory,
        on_delete=models.PROTECT,
        related_name="articles",
    )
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

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)
        if self.status == self.Status.PUBLISHED and self.published_at is None:
            self.published_at = timezone.now()
        if self.status != self.Status.PUBLISHED:
            self.published_at = None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
