from rest_framework import serializers
from .models import Author, Book, Category


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("name", "slug")


class CategorySerializer(serializers.ModelSerializer):
    book_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ("name", "name_fa", "name_en", "slug", "description", "book_count")
        read_only_fields = ("slug", "book_count")


class BookListSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True)
    categories = CategorySerializer(many=True)

    class Meta:
        model = Book
        fields = ("title", "slug", "authors", "categories", "language", "cover_image_url", "publication_year", "is_readable", "is_downloadable")


class BookDetailSerializer(BookListSerializer):
    class Meta(BookListSerializer.Meta):
        fields = BookListSerializer.Meta.fields + ("description", "publisher", "file_format", "file_size_bytes", "license_name")
