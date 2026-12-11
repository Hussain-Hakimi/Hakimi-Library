from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User
from .models import Author, Book, Category


class CatalogModelTests(TestCase):
    def test_unapproved_or_restricted_book_cannot_publish(self):
        book = Book(title="Restricted work", is_published=True)
        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_approved_book_still_requires_verified_private_file_to_publish(self):
        book = Book(title="Approved but missing file", is_published=True, rights_status=Book.RightsStatus.OPEN_ACCESS, rights_review_status=Book.ReviewStatus.APPROVED, distribution_permission=Book.DistributionPermission.NOT_REQUIRED)
        with self.assertRaises(ValidationError):
            book.full_clean()


class CatalogApiTests(TestCase):
    def setUp(self):
        author = Author.objects.create(name="Simin Daneshvar")
        category = Category.objects.create(name="Novel")
        self.book = Book.objects.create(title="Savushun", slug="savushun", rights_status=Book.RightsStatus.OPEN_ACCESS, rights_review_status=Book.ReviewStatus.APPROVED, distribution_permission=Book.DistributionPermission.NOT_REQUIRED)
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


class AdminUserManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="administrator",
            password="a-secure-password",
            role=User.Role.ADMIN,
        )
        self.suspended_user = User.objects.create_user(
            username="suspended-reader",
            password="a-secure-password",
            is_suspended=True,
        )
        self.client.force_login(self.admin)

    def test_unsuspending_a_user_restores_login_access(self):
        response = self.client.patch(
            reverse("admin-users"),
            {"id": self.suspended_user.pk, "is_suspended": False},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.suspended_user.refresh_from_db()
        self.assertFalse(self.suspended_user.is_suspended)
        self.assertTrue(self.suspended_user.is_active)

    def test_admin_cannot_assign_roles(self):
        response = self.client.patch(
            reverse("admin-users"),
            {"id": self.suspended_user.pk, "role": User.Role.ADMIN},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self.suspended_user.refresh_from_db()
        self.assertEqual(self.suspended_user.role, User.Role.MEMBER)

    def test_admin_cannot_assign_an_unknown_role(self):
        response = self.client.patch(
            reverse("admin-users"),
            {"id": self.suspended_user.pk, "role": "owner"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_admin_can_grant_article_publishing_to_an_editor(self):
        editor = User.objects.create_user(
            username="article-editor",
            password="a-secure-password",
            role=User.Role.EDITOR,
        )
        response = self.client.patch(
            reverse("admin-users"),
            {"id": editor.pk, "can_publish_articles": True},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        editor.refresh_from_db()
        self.assertTrue(editor.can_publish_articles)

    def test_publishing_grant_cannot_be_assigned_to_a_member(self):
        response = self.client.patch(
            reverse("admin-users"),
            {"id": self.suspended_user.pk, "can_publish_articles": True},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)


class SuperuserRoleCompatibilityTests(TestCase):
    def setUp(self):
        # createsuperuser sets Django's superuser flags; the custom library
        # role remains MEMBER unless explicitly changed.
        self.superuser = User.objects.create_superuser(
            username="root-admin",
            email="root@example.invalid",
            password="a-secure-password",
        )

    def test_django_superuser_is_exposed_as_super_admin(self):
        self.assertEqual(self.superuser.role, User.Role.MEMBER)
        self.client.force_login(self.superuser)

        profile = self.client.get(reverse("profile"))
        dashboard = self.client.get(reverse("admin-dashboard"))

        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json()["role"], User.Role.SUPER_ADMIN)
        self.assertEqual(dashboard.status_code, 200)

    def test_django_superuser_can_manage_bilingual_book_categories(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("admin-categories"),
            {
                "name": "Psychology",
                "name_en": "Psychology",
                "name_fa": "روان‌شناسی",
                "description_en": "Mind and behavior",
                "description_fa": "ذهن و رفتار",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["name_en"], "Psychology")
        self.assertEqual(response.json()["name_fa"], "روان‌شناسی")

        public_categories = self.client.get(reverse("category-list"))
        self.assertEqual(public_categories.status_code, 200)
        self.assertEqual(public_categories.json()[0]["name_fa"], "روان‌شناسی")


class UnicodeCatalogSlugTests(TestCase):
    def test_persian_book_title_generates_a_valid_unicode_slug(self):
        book = Book.objects.create(title="هفت عادت مردمان مؤثر")
        self.assertEqual(book.slug, "هفت-عادت-مردمان-مؤثر")

    def test_arabic_book_title_generates_a_valid_unicode_slug(self):
        book = Book.objects.create(title="العادات السبع للناس الأكثر فعالية")
        self.assertTrue(book.slug)
        self.assertTrue(any("\u0600" <= char <= "\u06ff" for char in book.slug))

    def test_persian_author_name_generates_a_valid_unicode_slug(self):
        author = Author.objects.create(name="استفان آر کاوی")
        self.assertEqual(author.slug, "استفان-آر-کاوی")

    def test_english_book_slug_remains_ascii_compatible(self):
        book = Book.objects.create(title="The 7 Habits of Highly Effective People")
        self.assertEqual(book.slug, "the-7-habits-of-highly-effective-people")


class BilingualCatalogApiTests(TestCase):
    def test_persian_title_is_searchable_and_unicode_slug_route_resolves(self):
        from apps.ingestion.models import BookFile

        author = Author.objects.create(
            name="استفان آر. کاوی",
            name_en="Stephen R. Covey",
            name_fa="استفان آر. کاوی",
        )
        book = Book.objects.create(
            title="هفت عادت مردمان مؤثر",
            title_fa="هفت عادت مردمان مؤثر",
            title_en="The 7 Habits of Highly Effective People",
            slug="هفت-عادت-مردمان-مؤثر",
            rights_status=Book.RightsStatus.OPEN_ACCESS,
            rights_review_status=Book.ReviewStatus.APPROVED,
            distribution_permission=Book.DistributionPermission.NOT_REQUIRED,
        )
        book.authors.add(author)
        BookFile.objects.create(
            book=book,
            storage_key="books/bilingual/persian-title.pdf",
            original_filename="persian-title.pdf",
            size_bytes=5,
            status=BookFile.UploadStatus.VERIFIED,
        )
        book.is_published = True
        book.is_readable = True
        book.save()

        search = self.client.get(reverse("book-list"), {"search": "هفت عادت"})
        self.assertEqual(search.status_code, 200)
        self.assertEqual(search.json()["count"], 1)
        self.assertEqual(search.json()["results"][0]["title_fa"], "هفت عادت مردمان مؤثر")

        detail = self.client.get(reverse("book-detail", kwargs={"slug": book.slug}))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["title_en"], "The 7 Habits of Highly Effective People")
        self.assertEqual(detail.json()["authors"][0]["name_en"], "Stephen R. Covey")


class ExistingPublicationCompatibilityTests(TestCase):
    def test_existing_published_book_remains_editable_with_legacy_permission_value(self):
        from apps.ingestion.models import BookFile
        book = Book.objects.create(
            title="Existing published title",
            slug="existing-published-title",
            rights_status=Book.RightsStatus.OPEN_ACCESS,
            rights_review_status=Book.ReviewStatus.APPROVED,
            distribution_permission=Book.DistributionPermission.NOT_REQUIRED,
        )
        BookFile.objects.create(
            book=book,
            storage_key="books/legacy/existing.pdf",
            original_filename="existing.pdf",
            size_bytes=5,
            status=BookFile.UploadStatus.VERIFIED,
        )
        book.is_published = True
        book.is_readable = True
        book.save()
        Book.objects.filter(pk=book.pk).update(
            distribution_permission=Book.DistributionPermission.UNKNOWN
        )
        book.refresh_from_db()
        book.description = "Existing public content remains editable."
        book.save()
        self.assertTrue(book.is_published)
