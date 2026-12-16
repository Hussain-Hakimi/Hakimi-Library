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


class PdfFirstBookPublishingTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="book-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        self.editor = User.objects.create_user(
            username="book-editor", password="a-secure-password", role=User.Role.EDITOR
        )
        self.client.force_login(self.admin)

    def test_only_administrators_can_create_pdf_first_sessions(self):
        self.client.force_login(self.editor)
        response = self.client.post(
            reverse("create-book-upload-session"),
            {"filename": "first-book.pdf", "size_bytes": 5},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_session_rejects_non_pdf_and_oversized_files(self):
        bad_type = self.client.post(
            reverse("create-book-upload-session"),
            {"filename": "book.exe", "size_bytes": 5},
            content_type="application/json",
        )
        too_large = self.client.post(
            reverse("create-book-upload-session"),
            {"filename": "book.pdf", "size_bytes": 100 * 1024 * 1024 + 1},
            content_type="application/json",
        )
        self.assertEqual(bad_type.status_code, 400)
        self.assertEqual(too_large.status_code, 400)

    def test_verified_pdf_can_be_finalized_once_without_reupload(self):
        from .models import BookUploadSession
        from apps.catalog.models import Author
        from .models import BookFile

        session = BookUploadSession.objects.create(
            created_by=self.admin,
            storage_key="book-staging/test-id/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            sha256="a" * 64,
            status=BookUploadSession.Status.VERIFIED,
            verified_at=timezone.now(),
            expires_at=timezone.now() + timedelta(days=7),
            metadata={
                "title": "PDF First Book",
                "authors": ["Writer One", "Writer Two"],
                "language": "fa",
                "category_ids": [],
                "description": "A test book",
                "publication_year": 2024,
                "publisher": "Test Press",
                "cover_image_url": "",
            },
        )

        first = self.client.post(reverse("finalize-book-upload-session", kwargs={"pk": session.pk}))
        second = self.client.post(reverse("finalize-book-upload-session", kwargs={"pk": session.pk}))

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json()["book_id"], second.json()["book_id"])
        book = Book.objects.get(pk=first.json()["book_id"])
        self.assertFalse(book.is_published)
        self.assertFalse(book.is_readable)
        self.assertFalse(book.is_downloadable)
        self.assertEqual(book.rights_status, Book.RightsStatus.UNKNOWN)
        self.assertEqual(book.rights_review_status, Book.ReviewStatus.PENDING)
        self.assertEqual(book.authors.count(), 2)
        attached_file = BookFile.objects.get(book=book)
        self.assertEqual(attached_file.storage_key, session.storage_key)
        self.assertEqual(attached_file.sha256, "a" * 64)
        self.assertEqual(Book.objects.count(), 1)
        super_admin = User.objects.create_user(
            username="book-review-super-admin",
            password="a-secure-password",
            role=User.Role.SUPER_ADMIN,
        )
        self.client.force_login(super_admin)
        review_queue = self.client.get(reverse("rights-review"))
        self.assertEqual(review_queue.status_code, 200)
        self.assertEqual([item["id"] for item in review_queue.json()], [book.pk])

    def test_finalization_requires_verified_pdf(self):
        from .models import BookUploadSession

        session = BookUploadSession.objects.create(
            created_by=self.admin,
            storage_key="book-staging/unverified/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            status=BookUploadSession.Status.UPLOADING,
            expires_at=timezone.now() + timedelta(days=7),
            metadata={"title": "Not verified", "authors": ["Writer"], "language": "fa"},
        )
        response = self.client.post(reverse("finalize-book-upload-session", kwargs={"pk": session.pk}))
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Book.objects.count(), 0)

    def test_upload_sessions_are_private_to_their_creator(self):
        from .models import BookUploadSession

        session = BookUploadSession.objects.create(
            created_by=self.admin,
            storage_key="book-staging/private/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            expires_at=timezone.now() + timedelta(days=7),
        )
        other_admin = User.objects.create_user(
            username="other-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        self.client.force_login(other_admin)
        response = self.client.get(reverse("get-book-upload-session", kwargs={"pk": session.pk}))
        self.assertEqual(response.status_code, 404)


class BilingualBookMetadataTests(TestCase):
    def setUp(self):
        from .models import BookUploadSession
        self.admin = User.objects.create_user(
            username="bilingual-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        self.session = BookUploadSession.objects.create(
            created_by=self.admin,
            storage_key="book-staging/bilingual/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            sha256="d" * 64,
            status=BookUploadSession.Status.VERIFIED,
            verified_at=timezone.now(),
            expires_at=timezone.now() + timedelta(days=7),
        )
        self.client.force_login(self.admin)

    def test_bilingual_metadata_is_saved_and_finalized(self):
        metadata = {
            "title": "The 7 Habits of Highly Effective People",
            "title_en": "The 7 Habits of Highly Effective People",
            "title_fa": "هفت عادت مردمان مؤثر",
            "authors": ["Stephen R. Covey"],
            "authors_en": ["Stephen R. Covey"],
            "authors_fa": ["استفان آر. کاوی"],
            "language": "fa",
            "original_language": "en",
            "original_title": "The 7 Habits of Highly Effective People",
            "publication_year": 2026,
            "publisher": "Test Publisher",
            "edition": "Second edition",
            "isbn13": "9780306406157",
            "page_count": 320,
            "short_description": "A short bilingual description.",
            "keywords": ["habits", "personal development"],
            "distribution_permission": "pending",
            "rights_holder": "Publisher",
            "source_of_pdf": "Publisher-provided copy",
            "category_ids": [],
        }
        saved = self.client.patch(
            reverse("save-book-upload-metadata", kwargs={"pk": self.session.pk}),
            metadata,
            content_type="application/json",
        )
        self.assertEqual(saved.status_code, 200, saved.content)
        finalized = self.client.post(
            reverse("finalize-book-upload-session", kwargs={"pk": self.session.pk})
        )
        self.assertEqual(finalized.status_code, 201, finalized.content)
        book = Book.objects.get(pk=finalized.json()["book_id"])
        author = book.authors.get()
        self.assertEqual(book.title_en, metadata["title_en"])
        self.assertEqual(book.title_fa, metadata["title_fa"])
        self.assertEqual(book.original_language, "en")
        self.assertEqual(book.isbn13, metadata["isbn13"])
        self.assertEqual(book.page_count, 320)
        self.assertEqual(author.name_en, "Stephen R. Covey")
        self.assertEqual(author.name_fa, "استفان آر. کاوی")
        self.assertEqual(book.uploaded_by, self.admin)
        self.assertFalse(book.is_published)

    def test_legacy_persian_session_finalizes_without_reupload(self):
        from .models import BookUploadSession
        self.session.metadata = {
            "title": "هفت عادت مردمان مؤثر",
            "authors": ["استفان آر. کاوی"],
            "language": "fa",
        }
        self.session.save(update_fields=["metadata"])
        response = self.client.post(
            reverse("finalize-book-upload-session", kwargs={"pk": self.session.pk})
        )
        self.assertEqual(response.status_code, 201, response.content)
        book = Book.objects.get(pk=response.json()["book_id"])
        self.assertIn("هفت", book.slug)
        self.assertEqual(book.authors.count(), 1)
        self.assertEqual(book.file.sha256, "d" * 64)


class SuperAdminPublishingPermissionTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="ordinary-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        self.super_admin = User.objects.create_user(
            username="rights-super-admin", password="a-secure-password", role=User.Role.SUPER_ADMIN
        )
        self.book = Book.objects.create(title="Rights controlled book", slug="rights-controlled-book")
        BookFile.objects.create(
            book=self.book,
            storage_key="books/rights-controlled/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            sha256="e" * 64,
            status=BookFile.UploadStatus.VERIFIED,
            verified_at=timezone.now(),
        )

    def test_ordinary_admin_cannot_read_or_decide_rights_review(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("rights-review")).status_code, 403)
        response = self.client.patch(
            reverse("rights-review"),
            {
                "book_id": self.book.pk,
                "rights_review_status": "approved",
                "rights_status": "permission_granted",
                "distribution_permission": "granted",
                "permission_source": "Signed permission",
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_ordinary_admin_cannot_publish_or_enable_reader_access(self):
        self.client.force_login(self.admin)
        response = self.client.patch(
            reverse("admin-books"),
            {"id": self.book.pk, "is_published": True, "is_readable": True},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        self.book.refresh_from_db()
        self.assertFalse(self.book.is_published)
        self.assertFalse(self.book.is_readable)

    def test_super_admin_can_approve_with_evidence_and_publish(self):
        self.client.force_login(self.super_admin)
        review = self.client.patch(
            reverse("rights-review"),
            {
                "book_id": self.book.pk,
                "rights_review_status": "approved",
                "rights_status": "permission_granted",
                "distribution_permission": "granted",
                "permission_source": "Signed written permission from the rights holder.",
                "rights_evidence_url": "https://example.com/permission.pdf",
                "rights_review_notes": "Evidence checked by Super Admin.",
            },
            content_type="application/json",
        )
        self.assertEqual(review.status_code, 200, review.content)
        publish = self.client.patch(
            reverse("admin-books"),
            {"id": self.book.pk, "is_published": True, "is_readable": True},
            content_type="application/json",
        )
        self.assertEqual(publish.status_code, 200, publish.content)
        self.book.refresh_from_db()
        self.assertTrue(self.book.is_published)
        self.assertTrue(self.book.is_readable)
        self.assertEqual(self.book.reviewed_by, self.super_admin)
        self.assertEqual(self.book.published_by, self.super_admin)
        self.assertIsNotNone(self.book.reviewed_at)
        self.assertIsNotNone(self.book.published_at)


class BookAssetUploadTests(TestCase):
    def setUp(self):
        from .models import BookUploadSession
        self.admin = User.objects.create_user(
            username="asset-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        self.session = BookUploadSession.objects.create(
            created_by=self.admin,
            storage_key="book-staging/assets/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            sha256="f" * 64,
            status=BookUploadSession.Status.VERIFIED,
            verified_at=timezone.now(),
            expires_at=timezone.now() + timedelta(days=7),
        )
        self.client.force_login(self.admin)

    def test_cover_upload_is_verified_and_attached_to_finalized_book(self):
        from .models import BookAsset
        with patch("apps.ingestion.views.asset_upload_url", return_value="https://storage.example/upload"):
            ticket = self.client.post(
                reverse("authorize-book-asset-upload", kwargs={"pk": self.session.pk}),
                {"kind": "cover", "filename": "cover.png", "content_type": "image/png", "size_bytes": 8},
                content_type="application/json",
            )
        self.assertEqual(ticket.status_code, 201, ticket.content)
        public_id = ticket.json()["public_id"]
        with (
            patch("apps.ingestion.views.head_object", return_value={"ContentType": "image/png", "ContentLength": 8}),
            patch("apps.ingestion.views.asset_signature", return_value=b"\x89PNG\r\n\x1a\n"),
            patch("apps.ingestion.views.sha256_object", return_value="a" * 64),
        ):
            verified = self.client.post(
                reverse("verify-book-asset-upload", kwargs={"pk": self.session.pk, "public_id": public_id})
            )
        self.assertEqual(verified.status_code, 200, verified.content)
        self.assertEqual(verified.json()["kind"], BookAsset.Kind.COVER)
        self.session.metadata = {"title": "Cover asset test book", "authors": ["Test Author"], "language": "en"}
        self.session.save(update_fields=["metadata"])

        finalized = self.client.post(
            reverse("finalize-book-upload-session", kwargs={"pk": self.session.pk}),
        )
        self.assertEqual(finalized.status_code, 201, finalized.content)
        book = Book.objects.get(pk=finalized.json()["book_id"])
        asset = BookAsset.objects.get(public_id=public_id)
        self.assertEqual(asset.book, book)
        self.assertIsNone(asset.session)
        self.assertEqual(book.cover_image_key, asset.storage_key)
        self.assertEqual(book.cover_image_url, f"/api/books/media/{asset.public_id}/")

    def test_rights_evidence_file_can_support_super_admin_approval(self):
        from .models import BookAsset
        with patch("apps.ingestion.views.asset_upload_url", return_value="https://storage.example/upload"):
            ticket = self.client.post(
                reverse("authorize-book-asset-upload", kwargs={"pk": self.session.pk}),
                {"kind": "rights_evidence", "filename": "permission.pdf", "content_type": "application/pdf", "size_bytes": 5},
                content_type="application/json",
            )
        self.assertEqual(ticket.status_code, 201, ticket.content)
        public_id = ticket.json()["public_id"]
        with (
            patch("apps.ingestion.views.head_object", return_value={"ContentType": "application/pdf", "ContentLength": 5}),
            patch("apps.ingestion.views.asset_signature", return_value=b"%PDF-"),
            patch("apps.ingestion.views.sha256_object", return_value="b" * 64),
        ):
            verified = self.client.post(
                reverse("verify-book-asset-upload", kwargs={"pk": self.session.pk, "public_id": public_id})
            )
        self.assertEqual(verified.status_code, 200, verified.content)
        self.session.metadata = {"title": "Evidence asset test book", "authors": ["Test Author"], "language": "en"}
        self.session.save(update_fields=["metadata"])
        finalized = self.client.post(reverse("finalize-book-upload-session", kwargs={"pk": self.session.pk}))
        self.assertEqual(finalized.status_code, 201, finalized.content)
        book = Book.objects.get(pk=finalized.json()["book_id"])
        super_admin = User.objects.create_user(
            username="asset-super-admin", password="a-secure-password", role=User.Role.SUPER_ADMIN
        )
        self.client.force_login(super_admin)
        review = self.client.patch(
            reverse("rights-review"),
            {
                "book_id": book.pk,
                "rights_review_status": "approved",
                "rights_status": "permission_granted",
                "distribution_permission": "granted",
            },
            content_type="application/json",
        )
        self.assertEqual(review.status_code, 200, review.content)
        queue = self.client.get(reverse("rights-review"))
        self.assertEqual(queue.status_code, 200)
        self.assertEqual(queue.json(), [])

    def test_asset_upload_rejects_svg_and_oversized_files(self):
        bad_type = self.client.post(
            reverse("authorize-book-asset-upload", kwargs={"pk": self.session.pk}),
            {"kind": "cover", "filename": "cover.svg", "content_type": "image/svg+xml", "size_bytes": 100},
            content_type="application/json",
        )
        too_large = self.client.post(
            reverse("authorize-book-asset-upload", kwargs={"pk": self.session.pk}),
            {"kind": "cover", "filename": "cover.png", "content_type": "image/png", "size_bytes": 10 * 1024 * 1024 + 1},
            content_type="application/json",
        )
        self.assertEqual(bad_type.status_code, 400)
        self.assertEqual(too_large.status_code, 400)


class BookAssetCleanupTests(TestCase):
    def test_expired_upload_session_cleanup_deletes_staged_assets_and_pdf(self):
        from .models import BookAsset, BookUploadSession
        admin = User.objects.create_user(
            username="cleanup-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        session = BookUploadSession.objects.create(
            created_by=admin,
            storage_key="book-staging/expired/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            expires_at=timezone.now() - timedelta(days=1),
        )
        BookAsset.objects.create(
            session=session,
            uploaded_by=admin,
            storage_key="book-assets/covers/expired/cover.png",
            original_filename="cover.png",
            content_type="image/png",
            size_bytes=8,
            kind=BookAsset.Kind.COVER,
        )
        with patch("apps.ingestion.management.commands.cleanup_book_upload_sessions.delete_object") as delete:
            call_command("cleanup_book_upload_sessions", "--apply", stdout=StringIO())
        self.assertEqual(delete.call_count, 2)
        self.assertFalse(BookUploadSession.objects.filter(pk=session.pk).exists())
        self.assertFalse(BookAsset.objects.filter(session=session).exists())

    def test_deleting_a_book_queues_its_asset_for_durable_storage_cleanup(self):
        from apps.articles.models import PendingStorageDeletion
        from .models import BookAsset
        book = Book.objects.create(title="Book with cover", slug="book-with-cover")
        key = "book-assets/covers/delete-test/cover.png"
        BookAsset.objects.create(
            book=book,
            uploaded_by=User.objects.create_user(
                username="asset-owner", password="a-secure-password", role=User.Role.ADMIN
            ),
            storage_key=key,
            original_filename="cover.png",
            content_type="image/png",
            size_bytes=8,
            kind=BookAsset.Kind.COVER,
            status=BookAsset.Status.VERIFIED,
        )
        book.delete()
        self.assertTrue(PendingStorageDeletion.objects.filter(storage_key=key).exists())

    def test_durable_deletion_worker_accepts_book_asset_namespace(self):
        from apps.articles.models import PendingStorageDeletion
        key = "book-assets/rights-evidence/cleanup/permission.pdf"
        item = PendingStorageDeletion.objects.create(storage_key=key)
        with patch("apps.articles.services.delete_media_object") as delete:
            call_command("process_storage_deletions", stdout=StringIO())
        delete.assert_called_once_with(key)
        self.assertFalse(PendingStorageDeletion.objects.filter(pk=item.pk).exists())


class PdfPageCountExtractionTests(TestCase):
    def test_pdf_verification_stores_extracted_page_count_when_available(self):
        from .models import BookUploadSession
        admin = User.objects.create_user(
            username="pagecount-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        session = BookUploadSession.objects.create(
            created_by=admin,
            storage_key="book-staging/page-count/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            status=BookUploadSession.Status.UPLOADING,
            expires_at=timezone.now() + timedelta(days=7),
        )
        self.client.force_login(admin)
        with (
            patch("apps.ingestion.views.head_object", return_value={"ContentType": "application/pdf", "ContentLength": 5}),
            patch("apps.ingestion.views.pdf_signature", return_value=b"%PDF-"),
            patch("apps.ingestion.views.sha256_object", return_value="c" * 64),
            patch("apps.ingestion.views.pdf_page_count", return_value=42),
        ):
            response = self.client.post(
                reverse("verify-book-session-upload", kwargs={"pk": session.pk})
            )
        self.assertEqual(response.status_code, 200, response.content)
        session.refresh_from_db()
        self.assertEqual(session.metadata["page_count"], 42)


class ResumableUploadSessionListTests(TestCase):
    def test_administrator_can_resume_only_their_own_unexpired_sessions(self):
        from .models import BookUploadSession
        admin = User.objects.create_user(
            username="resume-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        other_admin = User.objects.create_user(
            username="other-resume-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        first = BookUploadSession.objects.create(
            created_by=admin,
            storage_key="book-staging/resume/first.pdf",
            original_filename="first.pdf",
            size_bytes=5,
            expires_at=timezone.now() + timedelta(days=2),
        )
        second = BookUploadSession.objects.create(
            created_by=admin,
            storage_key="book-staging/resume/second.pdf",
            original_filename="second.pdf",
            size_bytes=5,
            expires_at=timezone.now() + timedelta(days=3),
        )
        BookUploadSession.objects.create(
            created_by=other_admin,
            storage_key="book-staging/resume/private.pdf",
            original_filename="private.pdf",
            size_bytes=5,
            expires_at=timezone.now() + timedelta(days=3),
        )
        self.client.force_login(admin)
        response = self.client.get(reverse("create-book-upload-session"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual({item["id"] for item in response.json()}, {first.pk, second.pk})
        self.assertNotIn("private.pdf", [item["filename"] for item in response.json()])


class FailedBookAssetFinalizationCleanupTests(TestCase):
    def test_failed_staged_asset_is_queued_when_book_is_finalized(self):
        from apps.articles.models import PendingStorageDeletion
        from .models import BookAsset, BookUploadSession
        admin = User.objects.create_user(
            username="failed-asset-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        session = BookUploadSession.objects.create(
            created_by=admin,
            storage_key="book-staging/failed-asset/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            sha256="9" * 64,
            status=BookUploadSession.Status.VERIFIED,
            verified_at=timezone.now(),
            expires_at=timezone.now() + timedelta(days=7),
            metadata={"title": "Failed asset cleanup", "authors": ["Test Author"], "language": "en"},
        )
        key = "book-assets/rights-evidence/failed/permission.pdf"
        BookAsset.objects.create(
            session=session,
            uploaded_by=admin,
            storage_key=key,
            original_filename="permission.pdf",
            content_type="application/pdf",
            size_bytes=5,
            kind=BookAsset.Kind.RIGHTS_EVIDENCE,
            status=BookAsset.Status.FAILED,
        )
        self.client.force_login(admin)
        response = self.client.post(reverse("finalize-book-upload-session", kwargs={"pk": session.pk}))
        self.assertEqual(response.status_code, 201, response.content)
        self.assertFalse(BookAsset.objects.filter(storage_key=key).exists())
        self.assertTrue(PendingStorageDeletion.objects.filter(storage_key=key).exists())


class ReturnedBookMetadataEditingTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="metadata-editor-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        self.super_admin = User.objects.create_user(
            username="metadata-editor-super", password="a-secure-password", role=User.Role.SUPER_ADMIN
        )
        self.book = Book.objects.create(
            title="Returned book",
            slug="returned-book",
            rights_review_status=Book.ReviewStatus.NEEDS_INFORMATION,
            rights_status=Book.RightsStatus.PERMISSION_GRANTED,
        )
        self.book.reviewed_by = self.super_admin
        self.book.reviewed_at = timezone.now()
        self.book.save()
        BookFile.objects.create(
            book=self.book,
            storage_key="books/returned/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            sha256="8" * 64,
            status=BookFile.UploadStatus.VERIFIED,
            verified_at=timezone.now(),
        )
        self.client.force_login(self.admin)

    def test_admin_can_edit_returned_book_without_reuploading_pdf(self):
        response = self.client.patch(
            reverse("update-unpublished-book-metadata", kwargs={"pk": self.book.pk}),
            {
                "title_en": "The 7 Habits of Highly Effective People",
                "title_fa": "هفت عادت مردمان مؤثر",
                "authors_en": ["Stephen R. Covey"],
                "authors_fa": ["استفان آر. کاوی"],
                "language": "fa",
                "original_language": "en",
                "publication_year": 2026,
                "publisher": "Test Publisher",
                "edition": "Second edition",
                "isbn13": "9780306406157",
                "page_count": 320,
                "category_ids": [],
                "distribution_permission": "granted",
                "rights_evidence_url": "https://example.com/permission.pdf",
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.book.refresh_from_db()
        self.assertEqual(self.book.title_fa, "هفت عادت مردمان مؤثر")
        self.assertEqual(self.book.rights_review_status, Book.ReviewStatus.PENDING)
        self.assertEqual(self.book.rights_status, Book.RightsStatus.UNKNOWN)
        self.assertIsNone(self.book.reviewed_by)
        self.assertEqual(self.book.file.storage_key, "books/returned/book.pdf")
        author = self.book.authors.get()
        self.assertEqual(author.name_en, "Stephen R. Covey")
        self.assertEqual(author.name_fa, "استفان آر. کاوی")

    def test_admin_cannot_edit_published_or_already_approved_books(self):
        self.book.is_published = True
        self.book.is_readable = True
        self.book.rights_review_status = Book.ReviewStatus.APPROVED
        self.book.rights_status = Book.RightsStatus.OPEN_ACCESS
        self.book.distribution_permission = Book.DistributionPermission.NOT_REQUIRED
        self.book.save()
        response = self.client.patch(
            reverse("update-unpublished-book-metadata", kwargs={"pk": self.book.pk}),
            {"title_en": "Changed"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)


class MultipleBilingualAuthorAlignmentTests(TestCase):
    def test_missing_translation_does_not_shift_author_pairs(self):
        from .models import BookUploadSession
        admin = User.objects.create_user(
            username="author-alignment-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        session = BookUploadSession.objects.create(
            created_by=admin,
            storage_key="book-staging/author-alignment/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            sha256="7" * 64,
            status=BookUploadSession.Status.VERIFIED,
            verified_at=timezone.now(),
            expires_at=timezone.now() + timedelta(days=7),
        )
        self.client.force_login(admin)
        metadata = {
            "title": "Three authors",
            "title_en": "Three authors",
            "title_fa": "سه نویسنده",
            "authors": ["Author One", "", "Author Three"],
            "authors_en": ["Author One", "", "Author Three"],
            "authors_fa": ["نویسنده یک", "نویسنده دو", "نویسنده سه"],
            "language": "fa",
            "category_ids": [],
        }
        saved = self.client.patch(
            reverse("save-book-upload-metadata", kwargs={"pk": session.pk}),
            metadata,
            content_type="application/json",
        )
        self.assertEqual(saved.status_code, 200, saved.content)
        finalized = self.client.post(reverse("finalize-book-upload-session", kwargs={"pk": session.pk}))
        self.assertEqual(finalized.status_code, 201, finalized.content)
        book = Book.objects.get(pk=finalized.json()["book_id"])
        authors = list(book.authors.order_by("id"))
        self.assertEqual(len(authors), 3)
        self.assertEqual(authors[1].name_en, "")
        self.assertEqual(authors[1].name_fa, "نویسنده دو")


class BookAssetIntegrityAuditTests(TestCase):
    def test_verified_book_asset_checksum_is_included_in_audit(self):
        from .models import BookAsset, BookUploadSession
        admin = User.objects.create_user(
            username="asset-audit-admin", password="a-secure-password", role=User.Role.ADMIN
        )
        session = BookUploadSession.objects.create(
            created_by=admin,
            storage_key="book-staging/audit/book.pdf",
            original_filename="book.pdf",
            size_bytes=5,
            expires_at=timezone.now() + timedelta(days=7),
        )
        asset = BookAsset.objects.create(
            session=session,
            uploaded_by=admin,
            storage_key="book-assets/covers/audit/cover.png",
            original_filename="cover.png",
            content_type="image/png",
            size_bytes=8,
            kind=BookAsset.Kind.COVER,
            status=BookAsset.Status.VERIFIED,
            sha256="",
        )
        with patch("apps.ingestion.management.commands.audit_storage_integrity.sha256_object", return_value="a" * 64):
            call_command("audit_storage_integrity", "--apply", stdout=StringIO())
        asset.refresh_from_db()
        self.assertEqual(asset.sha256, "a" * 64)
