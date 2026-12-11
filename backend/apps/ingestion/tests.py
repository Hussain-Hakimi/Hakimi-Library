from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from botocore.exceptions import ClientError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse
from apps.accounts.models import User
from apps.catalog.models import Book
from .models import BookFile, BulkImportItem


class BulkImportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="editor", password="a-secure-password", role=User.Role.EDITOR)
        self.client.force_login(self.user)

    def test_csv_marks_existing_title_and_author_as_duplicate(self):
        book = Book.objects.create(title="Existing", slug="existing")
        from apps.catalog.models import Author
        author = Author.objects.create(name="Writer")
        book.authors.add(author)
        response = self.client.post(reverse("import-csv"), {"filename": "books.csv", "csv": "filename,title,author,language\nexisting.pdf,Existing,Writer,fa\n"}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["items"][0]["status"], BulkImportItem.Status.DUPLICATE)



class PdfUploadIntegrityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="pdf-editor",
            password="a-secure-password",
            role=User.Role.EDITOR,
        )
        self.book = Book.objects.create(title="PDF test book", slug="pdf-test-book")
        self.file = BookFile.objects.create(
            book=self.book,
            storage_key="books/test-id/test.pdf",
            original_filename="test.pdf",
            size_bytes=5,
            status=BookFile.UploadStatus.UPLOADING,
        )
        self.client.force_login(self.user)

    def test_pdf_verification_stores_sha256(self):
        with (
            patch(
                "apps.ingestion.views.head_object",
                return_value={"ContentType": "application/pdf", "ContentLength": 5},
            ),
            patch("apps.ingestion.views.pdf_signature", return_value=b"%PDF-"),
            patch("apps.ingestion.views.sha256_object", return_value="b" * 64),
        ):
            response = self.client.post(
                reverse("verify-upload", kwargs={"pk": self.file.pk})
            )

        self.assertEqual(response.status_code, 200)
        self.file.refresh_from_db()
        self.assertEqual(self.file.status, BookFile.UploadStatus.VERIFIED)
        self.assertEqual(self.file.sha256, "b" * 64)

    def test_pdf_verification_rejects_size_mismatch(self):
        with (
            patch(
                "apps.ingestion.views.head_object",
                return_value={"ContentType": "application/pdf", "ContentLength": 6},
            ),
            patch("apps.ingestion.views.pdf_signature", return_value=b"%PDF-"),
            patch("apps.ingestion.views.sha256_object", return_value="b" * 64),
        ):
            response = self.client.post(
                reverse("verify-upload", kwargs={"pk": self.file.pk})
            )

        self.assertEqual(response.status_code, 400)
        self.file.refresh_from_db()
        self.assertEqual(self.file.status, BookFile.UploadStatus.FAILED)
        self.assertEqual(self.file.sha256, "")

    def test_reconciliation_recovers_valid_stale_upload(self):
        BookFile.objects.filter(pk=self.file.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )
        with (
            patch(
                "apps.ingestion.management.commands.reconcile_book_uploads.head_object",
                return_value={"ContentType": "application/pdf", "ContentLength": 5},
            ),
            patch("apps.ingestion.management.commands.reconcile_book_uploads.pdf_signature", return_value=b"%PDF-"),
            patch("apps.ingestion.management.commands.reconcile_book_uploads.sha256_object", return_value="c" * 64),
        ):
            call_command("reconcile_book_uploads", "--apply", stdout=StringIO())

        self.file.refresh_from_db()
        self.assertEqual(self.file.status, BookFile.UploadStatus.VERIFIED)
        self.assertEqual(self.file.sha256, "c" * 64)

    def test_reconciliation_removes_missing_stale_upload_record_only(self):
        BookFile.objects.filter(pk=self.file.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )
        missing = ClientError(
            {"Error": {"Code": "404", "Message": "Not Found"}},
            "HeadObject",
        )
        with patch("apps.ingestion.management.commands.reconcile_book_uploads.head_object", side_effect=missing):
            call_command("reconcile_book_uploads", "--apply", stdout=StringIO())

        self.assertFalse(BookFile.objects.filter(pk=self.file.pk).exists())
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())

    def test_reconciliation_dry_run_does_not_delete_missing_upload_record(self):
        BookFile.objects.filter(pk=self.file.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )
        missing = ClientError(
            {"Error": {"Code": "404", "Message": "Not Found"}},
            "HeadObject",
        )
        with patch("apps.ingestion.management.commands.reconcile_book_uploads.head_object", side_effect=missing):
            call_command("reconcile_book_uploads", stdout=StringIO())

        self.assertTrue(BookFile.objects.filter(pk=self.file.pk).exists())
