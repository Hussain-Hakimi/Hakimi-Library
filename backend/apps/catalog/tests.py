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

    def test_django_superuser_can_access_admin_dashboard_even_with_member_role(self):
        root = User.objects.create_superuser(
            username="root-admin",
            email="root@example.com",
            password="a-secure-password",
        )
        self.client.force_login(root)

        response = self.client.get(reverse("admin-dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(root.role, User.Role.MEMBER)


class AdminCategoryManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="category-admin",
            password="a-secure-password",
            role=User.Role.ADMIN,
        )
        self.category = Category.objects.create(
            name="Science",
            name_fa="دانش",
            name_en="Science",
        )
        self.client.force_login(self.admin)

    def test_admin_can_create_bilingual_category(self):
        response = self.client.post(
            reverse("admin-categories"),
            {
                "name": "Psychology",
                "name_fa": "روان‌شناسی",
                "name_en": "Psychology",
                "description": "The study of mind and behavior.",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["name_fa"], "روان‌شناسی")
        self.assertEqual(response.json()["name_en"], "Psychology")
        self.assertTrue(Category.objects.filter(slug="psychology").exists())

    def test_admin_can_update_category_labels(self):
        response = self.client.patch(
            reverse("admin-categories"),
            {
                "slug": self.category.slug,
                "name": "Science",
                "name_fa": "علوم",
                "name_en": "Sciences",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.category.refresh_from_db()
        self.assertEqual(self.category.name_fa, "علوم")
        self.assertEqual(self.category.name_en, "Sciences")

    def test_admin_can_delete_unused_category(self):
        response = self.client.delete(
            reverse("admin-categories") + f"?slug={self.category.slug}",
        )

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Category.objects.filter(pk=self.category.pk).exists())

    def test_admin_cannot_delete_category_assigned_to_a_book(self):
        book = Book.objects.create(title="Unpublished test book", slug="unpublished-test-book")
        book.categories.add(self.category)

        response = self.client.delete(
            reverse("admin-categories") + f"?slug={self.category.slug}",
        )

        self.assertEqual(response.status_code, 409)
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
