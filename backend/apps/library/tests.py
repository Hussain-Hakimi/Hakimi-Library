from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User
from apps.catalog.models import Book


class PersonalLibraryApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="reader", password="a-secure-password")
        self.book = Book.objects.create(title="Approved", slug="approved", rights_status=Book.RightsStatus.OPEN_ACCESS, rights_review_status=Book.ReviewStatus.APPROVED, distribution_permission=Book.DistributionPermission.NOT_REQUIRED)
        from apps.ingestion.models import BookFile
        BookFile.objects.create(book=self.book, storage_key="books/test/approved.pdf", original_filename="approved.pdf", status=BookFile.UploadStatus.VERIFIED)
        self.book.is_published = True
        self.book.is_readable = True
        self.book.save()
        self.client.force_login(self.user)

    def test_favorites_are_unique(self):
        response = self.client.post(reverse("favorites"), {"slug": self.book.slug}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        second = self.client.post(reverse("favorites"), {"slug": self.book.slug}, content_type="application/json")
        self.assertEqual(second.status_code, 200)

    def test_reading_requires_rights_approved_book(self):
        response = self.client.post(reverse("start-reading", kwargs={"slug": self.book.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["signed_url"])
