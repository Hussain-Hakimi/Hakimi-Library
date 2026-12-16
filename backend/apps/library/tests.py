from unittest.mock import patch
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
        self.book.is_downloadable = True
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


class BookDownloadAnalyticsTests(PersonalLibraryApiTests):
    @patch("apps.ingestion.storage.download_url", return_value="https://storage.example/signed.pdf")
    def test_download_count_records_only_successful_signed_url_issuance(self, mocked_download_url):
        from .models import BookDownload
        response = self.client.post(reverse("download-book", kwargs={"slug": self.book.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["signed_url"], "https://storage.example/signed.pdf")
        self.assertEqual(BookDownload.objects.filter(book=self.book, user=self.user).count(), 1)
        mocked_download_url.assert_called_once_with("books/test/approved.pdf")

    @patch("apps.ingestion.storage.download_url", side_effect=RuntimeError("storage unavailable"))
    def test_failed_download_url_issuance_is_not_counted(self, mocked_download_url):
        from .models import BookDownload
        response = self.client.post(reverse("download-book", kwargs={"slug": self.book.slug}))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(BookDownload.objects.filter(book=self.book).count(), 0)

    def test_download_requires_download_permission(self):
        from .models import BookDownload
        self.book.is_downloadable = False
        self.book.save()
        response = self.client.post(reverse("download-book", kwargs={"slug": self.book.slug}))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(BookDownload.objects.filter(book=self.book).count(), 0)
