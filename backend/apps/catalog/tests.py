from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from .models import Author, Book, Category


class CatalogModelTests(TestCase):
    def test_unapproved_or_restricted_book_cannot_publish(self):
        book = Book(title="Restricted work", is_published=True)
        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_approved_book_still_requires_verified_private_file_to_publish(self):
        book = Book(title="Approved but missing file", is_published=True, rights_status=Book.RightsStatus.OPEN_ACCESS, rights_review_status=Book.ReviewStatus.APPROVED)
        with self.assertRaises(ValidationError):
            book.full_clean()


class CatalogApiTests(TestCase):
    def setUp(self):
        author = Author.objects.create(name="Simin Daneshvar")
        category = Category.objects.create(name="Novel")
        self.book = Book.objects.create(title="Savushun", slug="savushun", rights_status=Book.RightsStatus.OPEN_ACCESS, rights_review_status=Book.ReviewStatus.APPROVED)
        from apps.ingestion.models import BookFile
        BookFile.objects.create(book=self.book, storage_key="books/test/savushun.pdf", original_filename="savushun.pdf", status=BookFile.UploadStatus.VERIFIED)
        self.book.is_published = True
        self.book.is_readable = True
        self.book.save()
        self.book.authors.add(author)
        self.book.categories.add(category)

    def test_catalog_exposes_only_approved_published_books(self):
        response = self.client.get(reverse("book-list"), {"search": "Savushun"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["slug"], "savushun")

    def test_detail_hides_unapproved_content(self):
        hidden = Book.objects.create(title="Unreviewed", slug="unreviewed")
        response = self.client.get(reverse("book-detail", kwargs={"slug": hidden.slug}))
        self.assertEqual(response.status_code, 404)
