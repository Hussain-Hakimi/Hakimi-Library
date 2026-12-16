from rest_framework import serializers
from .models import Author, Book, Category


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("name", "name_en", "name_fa", "slug")


class CategorySerializer(serializers.ModelSerializer):
    book_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ("id", "name", "name_en", "name_fa", "slug", "description", "description_en", "description_fa", "book_count")


class BookListSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True)
    categories = CategorySerializer(many=True)

    class Meta:
        model = Book
        fields = (
            "title", "title_en", "title_fa", "slug", "authors", "categories",
            "language", "cover_image_url", "publication_year", "short_description",
            "is_readable", "is_downloadable",
        )


class BookDetailSerializer(BookListSerializer):
    class Meta(BookListSerializer.Meta):
        fields = BookListSerializer.Meta.fields + (
            "description", "publisher", "file_format", "file_size_bytes",
            "license_name", "original_title", "original_language", "edition",
            "isbn10", "isbn13", "page_count", "keywords",
        )


class AdminBookSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True)
    categories = CategorySerializer(many=True)
    has_verified_file = serializers.SerializerMethodField()
    reader_count = serializers.IntegerField(read_only=True)
    save_count = serializers.IntegerField(read_only=True)
    download_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Book
        fields = (
            "id", "title", "title_en", "title_fa", "slug", "authors", "categories",
            "is_published", "is_readable", "is_downloadable",
            "rights_review_status", "rights_status", "distribution_permission",
            "publication_year", "has_verified_file", "language", "original_title",
            "original_language", "description", "short_description", "publisher",
            "edition", "isbn10", "isbn13", "page_count", "keywords",
            "cover_image_url", "source_of_pdf", "rights_holder",
            "distribution_permission", "permission_source", "rights_evidence_url",
            "license_name", "rights_review_notes", "reader_count", "save_count", "download_count",
        )

    def get_has_verified_file(self, book):
        from apps.ingestion.models import BookFile
        return hasattr(book, "file") and book.file.status == BookFile.UploadStatus.VERIFIED
