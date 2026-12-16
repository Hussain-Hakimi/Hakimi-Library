from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.catalog.models import Book


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("user", "book"), name="unique_user_favorite")]
        ordering = ("-created_at",)


class ReadingProgress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reading_progress")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reading_progress")
    current_page = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    total_pages = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    percent_complete = models.DecimalField(max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("user", "book"), name="unique_user_book_progress")]
        ordering = ("-updated_at",)


class ReadingHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reading_history")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reading_history")
    first_opened_at = models.DateTimeField(auto_now_add=True)
    last_opened_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("user", "book"), name="unique_user_book_history")]
        ordering = ("-last_opened_at",)


class BookDownload(models.Model):
    """A successful issuance of a short-lived, authorized PDF download URL."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="book_downloads")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="download_events")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("book", "-created_at"), name="book_download_date_idx")]
