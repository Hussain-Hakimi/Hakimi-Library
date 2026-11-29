from rest_framework import serializers
from .models import BookFile, BulkImport, BulkImportItem


class BookFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookFile
        fields = ("id", "book", "original_filename", "size_bytes", "sha256", "status", "failure_reason", "created_at", "verified_at")
        read_only_fields = fields


class BulkImportItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BulkImportItem
        fields = ("id", "row_number", "filename", "metadata", "status", "error_message", "book")


class BulkImportSerializer(serializers.ModelSerializer):
    items = BulkImportItemSerializer(many=True, read_only=True)
    class Meta:
        model = BulkImport
        fields = ("id", "source_filename", "status", "summary", "created_at", "completed_at", "items")
