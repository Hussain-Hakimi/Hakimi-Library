from rest_framework import serializers
from apps.catalog.serializers import BookListSerializer
from .models import Favorite, ReadingHistory, ReadingProgress


class FavoriteSerializer(serializers.ModelSerializer):
    book = BookListSerializer(read_only=True)
    class Meta:
        model = Favorite
        fields = ("id", "book", "created_at")


class ReadingProgressSerializer(serializers.ModelSerializer):
    book = BookListSerializer(read_only=True)
    class Meta:
        model = ReadingProgress
        fields = ("book", "current_page", "total_pages", "percent_complete", "updated_at")


class ReadingProgressUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReadingProgress
        fields = ("current_page", "total_pages", "percent_complete")


class ReadingHistorySerializer(serializers.ModelSerializer):
    book = BookListSerializer(read_only=True)
    progress = serializers.SerializerMethodField()
    class Meta:
        model = ReadingHistory
        fields = ("book", "first_opened_at", "last_opened_at", "progress")
    def get_progress(self, history):
        progress = getattr(history.book, "_progress_for_user", None)
        return ReadingProgressSerializer(progress).data if progress else None
