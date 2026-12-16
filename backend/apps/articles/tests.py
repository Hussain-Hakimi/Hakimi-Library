from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from botocore.exceptions import ClientError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse
from unittest.mock import patch

from apps.accounts.models import User
from .models import Article, ArticleCategory, ArticleMedia, PendingStorageDeletion


class ArticleApiTests(TestCase):
    def setUp(self):
        self.category = ArticleCategory.objects.create(
            name="Artificial Intelligence",
            slug="artificial-intelligence",
        )
        self.member = User.objects.create_user(
            username="member",
            password="a-secure-password",
            role=User.Role.MEMBER,
        )
        self.editor = User.objects.create_user(
            username="editor",
            password="a-secure-password",
            role=User.Role.EDITOR,
        )
        self.publisher = User.objects.create_user(
            username="publisher",
            password="a-secure-password",
            role=User.Role.EDITOR,
            can_publish_articles=True,
        )
        self.admin = User.objects.create_user(
            username="admin",
            password="a-secure-password",
            role=User.Role.ADMIN,
        )

    def test_public_api_hides_draft_articles(self):
        article = Article.objects.create(
            title="Private draft",
            slug="private-draft",
            author=self.editor,
            category=self.category,
            status=Article.Status.DRAFT,
        )
        self.assertEqual(
            self.client.get(
                reverse("article-detail", kwargs={"slug": article.slug})
            ).status_code,
            404,
        )
        list_response = self.client.get(reverse("article-list"))
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(list_response.json()["count"], 0)

    def test_published_article_is_public(self):
        article = Article.objects.create(
            title="Public article",
            slug="public-article",
            author=self.editor,
            category=self.category,
            status=Article.Status.PUBLISHED,
        )
        detail = self.client.get(
            reverse("article-detail", kwargs={"slug": article.slug})
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["slug"], "public-article")

    def test_member_cannot_publish_or_create_articles(self):
        article = Article.objects.create(
            title="Member draft",
            slug="member-draft",
            author=self.editor,
            category=self.category,
            status=Article.Status.DRAFT,
        )
        self.client.force_login(self.member)
        publish = self.client.post(
            reverse("admin-article-publish", kwargs={"pk": article.pk})
        )
        create = self.client.post(
            reverse("admin-article-list"),
            {"title": "Unauthorized", "category": self.category.pk},
            content_type="application/json",
        )
        self.assertEqual(publish.status_code, 403)
        self.assertEqual(create.status_code, 403)

    def test_editor_can_create_and_save_draft_but_not_publish_without_grant(self):
        self.client.force_login(self.editor)
        create = self.client.post(
            reverse("admin-article-list"),
            {
                "title": "Editor draft",
                "excerpt": "An editor draft",
                "category": self.category.pk,
                "content": {"type": "doc", "content": []},
            },
            content_type="application/json",
        )
        self.assertEqual(create.status_code, 201)
        article = Article.objects.get(slug="editor-draft")
        publish = self.client.post(
            reverse("admin-article-publish", kwargs={"pk": article.pk})
        )
        self.assertEqual(publish.status_code, 403)

    def test_editor_without_grant_cannot_publish_through_patch(self):
        article = Article.objects.create(
            title="Protected status",
            slug="protected-status",
            author=self.editor,
            category=self.category,
        )
        self.client.force_login(self.editor)
        response = self.client.patch(
            reverse("admin-article-detail", kwargs={"pk": article.pk}),
            {"status": Article.Status.PUBLISHED},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        article.refresh_from_db()
        self.assertEqual(article.status, Article.Status.DRAFT)

    def test_editor_without_grant_cannot_unpublish_or_delete_published_articles(self):
        article = Article.objects.create(
            title="Published article",
            slug="published-article-for-editor",
            author=self.editor,
            category=self.category,
            status=Article.Status.PUBLISHED,
        )
        self.client.force_login(self.editor)
        unpublish = self.client.patch(
            reverse("admin-article-detail", kwargs={"pk": article.pk}),
            {"status": Article.Status.DRAFT},
            content_type="application/json",
        )
        delete = self.client.delete(
            reverse("admin-article-detail", kwargs={"pk": article.pk})
        )
        self.assertEqual(unpublish.status_code, 403)
        self.assertEqual(delete.status_code, 403)
        article.refresh_from_db()
        self.assertEqual(article.status, Article.Status.PUBLISHED)

    def test_granted_editor_can_publish_and_unpublish(self):
        article = Article.objects.create(
            title="Granted draft",
            slug="granted-draft",
            author=self.publisher,
            category=self.category,
            status=Article.Status.DRAFT,
        )
        self.client.force_login(self.publisher)
        publish = self.client.post(
            reverse("admin-article-publish", kwargs={"pk": article.pk})
        )
        self.assertEqual(publish.status_code, 200)
        article.refresh_from_db()
        self.assertEqual(article.status, Article.Status.PUBLISHED)
        unpublish = self.client.post(
            reverse("admin-article-unpublish", kwargs={"pk": article.pk})
        )
        self.assertEqual(unpublish.status_code, 200)
        article.refresh_from_db()
        self.assertEqual(article.status, Article.Status.DRAFT)

    def test_admin_can_publish_without_editor_grant(self):
        article = Article.objects.create(
            title="Admin draft",
            slug="admin-draft",
            author=self.admin,
            category=self.category,
            status=Article.Status.DRAFT,
        )
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("admin-article-publish", kwargs={"pk": article.pk})
        )
        self.assertEqual(response.status_code, 200)

    def test_publishing_rejects_unverified_inline_media(self):
        article = Article.objects.create(
            title="Article with an unverified image",
            slug="article-unverified-image",
            author=self.publisher,
            category=self.category,
            content={
                "type": "doc",
                "content": [
                    {
                        "type": "image",
                        "attrs": {
                            "src": "/api/articles/media/00000000-0000-0000-0000-000000000000/",
                            "media_id": "00000000-0000-0000-0000-000000000000",
                        },
                    }
                ],
            },
        )
        self.client.force_login(self.publisher)
        response = self.client.post(
            reverse("admin-article-publish", kwargs={"pk": article.pk})
        )
        self.assertEqual(response.status_code, 400)
        article.refresh_from_db()
        self.assertEqual(article.status, Article.Status.DRAFT)

    def test_verified_inline_media_can_be_published_and_served(self):
        article = Article.objects.create(
            title="Article with image",
            slug="article-with-image",
            author=self.publisher,
            category=self.category,
        )
        media = ArticleMedia.objects.create(
            article=article,
            uploaded_by=self.publisher,
            storage_key="articles/inline/image.png",
            original_filename="image.png",
            content_type="image/png",
            size_bytes=8,
            purpose=ArticleMedia.Purpose.INLINE,
            verified=True,
        )
        article.content = {
            "type": "doc",
            "content": [
                {
                    "type": "image",
                    "attrs": {
                        "src": f"/api/articles/media/{media.public_id}/",
                        "media_id": str(media.public_id),
                    },
                }
            ],
        }
        article.save()
        self.client.force_login(self.publisher)
        published = self.client.post(
            reverse("admin-article-publish", kwargs={"pk": article.pk})
        )
        self.assertEqual(published.status_code, 200)
        with patch(
            "apps.articles.views.read_article_object",
            return_value=b"\x89PNG\r\n\x1a\n",
        ):
            image = self.client.get(
                reverse("article-media", kwargs={"public_id": media.public_id})
            )
        self.assertEqual(image.status_code, 200)
        self.assertEqual(image["Content-Type"], "image/png")
        self.assertEqual(image["X-Content-Type-Options"], "nosniff")

    def test_draft_article_media_is_not_public(self):
        article = Article.objects.create(
            title="Draft with image",
            slug="draft-with-image",
            author=self.editor,
            category=self.category,
        )
        media = ArticleMedia.objects.create(
            article=article,
            uploaded_by=self.editor,
            storage_key="articles/inline/draft.png",
            original_filename="draft.png",
            content_type="image/png",
            size_bytes=8,
            purpose=ArticleMedia.Purpose.INLINE,
            verified=True,
        )
        response = self.client.get(
            reverse("article-media", kwargs={"public_id": media.public_id})
        )
        self.assertEqual(response.status_code, 404)

    def test_media_verification_checks_signature_and_stored_metadata(self):
        article = Article.objects.create(
            title="Media verification",
            slug="media-verification",
            author=self.editor,
            category=self.category,
        )
        media = ArticleMedia.objects.create(
            article=article,
            uploaded_by=self.editor,
            storage_key="articles/inline/check.png",
            original_filename="check.png",
            content_type="image/png",
            size_bytes=8,
            purpose=ArticleMedia.Purpose.INLINE,
        )
        self.client.force_login(self.editor)
        with (
            patch(
                "apps.articles.views.head_article_object",
                return_value={"ContentLength": 8, "ContentType": "image/png"},
            ),
            patch(
                "apps.articles.views.article_object_signature",
                return_value=b"\x89PNG\r\n\x1a\n",
            ),
            patch(
                "apps.articles.views.article_object_sha256",
                return_value="a" * 64,
            ),
        ):
            response = self.client.post(
                reverse(
                    "admin-article-media-verify",
                    kwargs={"public_id": media.public_id},
                )
            )
        self.assertEqual(response.status_code, 200)
        media.refresh_from_db()
        self.assertTrue(media.verified)
        self.assertEqual(media.sha256, "a" * 64)

    def test_article_delete_queues_cover_and_inline_objects_for_storage_cleanup(self):
        article = Article.objects.create(
            title="Article with stored media",
            slug="article-with-stored-media",
            author=self.admin,
            category=self.category,
            cover_image_key="articles/covers/cover.png",
        )
        ArticleMedia.objects.create(
            article=article,
            uploaded_by=self.admin,
            storage_key="articles/covers/cover.png",
            original_filename="cover.png",
            content_type="image/png",
            size_bytes=8,
            purpose=ArticleMedia.Purpose.COVER,
            verified=True,
        )
        ArticleMedia.objects.create(
            article=article,
            uploaded_by=self.admin,
            storage_key="articles/inline/body.png",
            original_filename="body.png",
            content_type="image/png",
            size_bytes=8,
            purpose=ArticleMedia.Purpose.INLINE,
            verified=True,
        )
        self.client.force_login(self.admin)
        response = self.client.delete(
            reverse("admin-article-detail", kwargs={"pk": article.pk})
        )
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Article.objects.filter(pk=article.pk).exists())
        queued_keys = set(
            PendingStorageDeletion.objects.values_list("storage_key", flat=True)
        )
        self.assertEqual(
            queued_keys,
            {"articles/covers/cover.png", "articles/inline/body.png"},
        )

    def test_pending_article_storage_deletions_are_removed_after_success(self):
        pending = PendingStorageDeletion.objects.create(
            storage_key="articles/inline/retry.png"
        )
        with patch("apps.articles.services.delete_article_object") as delete_object:
            from apps.articles.services import process_pending_storage_deletions

            result = process_pending_storage_deletions()
        self.assertEqual(result, {"deleted": 1, "failed": 0})
        delete_object.assert_called_once_with("articles/inline/retry.png")
        self.assertFalse(PendingStorageDeletion.objects.filter(pk=pending.pk).exists())

    def test_pending_article_storage_deletion_remains_queued_after_failure(self):
        pending = PendingStorageDeletion.objects.create(
            storage_key="articles/inline/retry-failure.png"
        )
        with patch(
            "apps.articles.services.delete_article_object",
            side_effect=RuntimeError("storage temporarily unavailable"),
        ):
            from apps.articles.services import process_pending_storage_deletions

            result = process_pending_storage_deletions()
        self.assertEqual(result, {"deleted": 0, "failed": 1})
        pending.refresh_from_db()
        self.assertEqual(pending.attempts, 1)
        self.assertIn("storage temporarily unavailable", pending.last_error)

    def test_media_verification_rejects_mismatched_magic_bytes(self):
        article = Article.objects.create(
            title="Invalid media",
            slug="invalid-media",
            author=self.editor,
            category=self.category,
        )
        media = ArticleMedia.objects.create(
            article=article,
            uploaded_by=self.editor,
            storage_key="articles/inline/not-a-png.png",
            original_filename="not-a-png.png",
            content_type="image/png",
            size_bytes=8,
            purpose=ArticleMedia.Purpose.INLINE,
        )
        self.client.force_login(self.editor)
        with (
            patch(
                "apps.articles.views.head_article_object",
                return_value={"ContentLength": 8, "ContentType": "image/png"},
            ),
            patch(
                "apps.articles.views.article_object_signature",
                return_value=b"not a png",
            ),
        ):
            response = self.client.post(
                reverse(
                    "admin-article-media-verify",
                    kwargs={"public_id": media.public_id},
                )
            )
        self.assertEqual(response.status_code, 400)
        media.refresh_from_db()
        self.assertFalse(media.verified)

    def test_staff_upload_creates_private_media_record_and_signed_url(self):
        article = Article.objects.create(
            title="Upload media",
            slug="upload-media",
            author=self.editor,
            category=self.category,
        )
        self.client.force_login(self.editor)
        with patch(
            "apps.articles.views.article_upload_url",
            return_value="https://private-storage.example.invalid/signed",
        ):
            response = self.client.post(
                reverse("admin-article-media-upload"),
                {
                    "article_id": article.pk,
                    "filename": "cover.png",
                    "size_bytes": 100,
                    "content_type": "image/png",
                    "purpose": "cover",
                },
                content_type="application/json",
            )
        self.assertEqual(response.status_code, 201)
        media = ArticleMedia.objects.get(public_id=response.json()["public_id"])
        self.assertFalse(media.verified)
        self.assertTrue(media.storage_key.startswith("articles/covers/"))


class ArticleUploadReconciliationTests(TestCase):
    def setUp(self):
        self.editor = User.objects.create_user(
            username="media-reconcile-editor",
            password="a-secure-password",
            role=User.Role.EDITOR,
        )
        category = ArticleCategory.objects.create(
            name="Media reconciliation",
            slug="media-reconciliation",
        )
        self.article = Article.objects.create(
            title="Media reconciliation article",
            slug="media-reconciliation-article",
            author=self.editor,
            category=category,
        )
        self.media = ArticleMedia.objects.create(
            article=self.article,
            uploaded_by=self.editor,
            storage_key="articles/inline/stale.png",
            original_filename="stale.png",
            content_type="image/png",
            size_bytes=8,
            purpose=ArticleMedia.Purpose.INLINE,
        )
        ArticleMedia.objects.filter(pk=self.media.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )

    def test_article_upload_reconciliation_dry_run_preserves_missing_record(self):
        missing = ClientError(
            {"Error": {"Code": "404", "Message": "Not Found"}},
            "HeadObject",
        )
        with patch("apps.articles.management.commands.reconcile_article_uploads.head_article_object", side_effect=missing):
            call_command("reconcile_article_uploads", stdout=StringIO())
        self.assertTrue(ArticleMedia.objects.filter(pk=self.media.pk).exists())

    def test_article_upload_reconciliation_removes_missing_record_on_apply(self):
        missing = ClientError(
            {"Error": {"Code": "404", "Message": "Not Found"}},
            "HeadObject",
        )
        with patch("apps.articles.management.commands.reconcile_article_uploads.head_article_object", side_effect=missing):
            call_command("reconcile_article_uploads", "--apply", stdout=StringIO())
        self.assertFalse(ArticleMedia.objects.filter(pk=self.media.pk).exists())
        self.assertTrue(Article.objects.filter(pk=self.article.pk).exists())

    def test_article_upload_reconciliation_recovers_valid_image_and_hash(self):
        with (
            patch(
                "apps.articles.management.commands.reconcile_article_uploads.head_article_object",
                return_value={"ContentLength": 8, "ContentType": "image/png"},
            ),
            patch(
                "apps.articles.management.commands.reconcile_article_uploads.article_object_signature",
                return_value=b"\x89PNG\r\n\x1a\n",
            ),
            patch(
                "apps.articles.management.commands.reconcile_article_uploads.article_object_sha256",
                return_value="d" * 64,
            ),
        ):
            call_command("reconcile_article_uploads", "--apply", stdout=StringIO())
        self.media.refresh_from_db()
        self.assertTrue(self.media.verified)
        self.assertEqual(self.media.sha256, "d" * 64)


class ArticleCategoryPermissionTests(TestCase):
    def setUp(self):
        self.editor = User.objects.create_user(
            username="category-editor",
            password="a-secure-password",
            role=User.Role.EDITOR,
        )
        self.admin = User.objects.create_user(
            username="category-admin",
            password="a-secure-password",
            role=User.Role.ADMIN,
        )

    def test_editor_can_read_categories_but_cannot_manage_them(self):
        self.client.force_login(self.editor)
        listing = self.client.get(reverse("admin-article-category-list"))
        create = self.client.post(
            reverse("admin-article-category-list"),
            {
                "name": "Science",
                "name_en": "Science",
                "name_fa": "علوم",
            },
            content_type="application/json",
        )

        self.assertEqual(listing.status_code, 200)
        self.assertEqual(create.status_code, 403)

    def test_administrator_can_create_bilingual_article_category(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("admin-article-category-list"),
            {
                "name": "Science",
                "name_en": "Science",
                "name_fa": "علوم",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["name_en"], "Science")
        self.assertEqual(response.json()["name_fa"], "علوم")


class ArticleMultipleCategoryTests(ArticleApiTests):
    def test_existing_primary_category_is_preserved_and_multiple_categories_can_be_assigned(self):
        secondary = ArticleCategory.objects.create(name="Software Engineering", slug="software-engineering")
        article = Article.objects.create(
            title="Multiple topics", slug="multiple-topics", author=self.editor,
            category=self.category, status=Article.Status.PUBLISHED,
        )
        self.client.force_login(self.editor)
        response = self.client.patch(
            reverse("admin-article-detail", kwargs={"pk": article.pk}),
            {"category": self.category.pk, "category_ids": [self.category.pk, secondary.pk]},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        article.refresh_from_db()
        self.assertEqual(set(article.categories.values_list("id", flat=True)), {self.category.pk, secondary.pk})
        self.assertEqual(article.category_id, self.category.pk)

    def test_public_category_filter_matches_secondary_categories(self):
        secondary = ArticleCategory.objects.create(name="Computer Science", slug="computer-science")
        article = Article.objects.create(
            title="Computer science topic", slug="computer-science-topic", author=self.editor,
            category=self.category, status=Article.Status.PUBLISHED,
        )
        article.categories.add(secondary)
        response = self.client.get(reverse("article-list"), {"category": secondary.slug})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["slug"], article.slug)
