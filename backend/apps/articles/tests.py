from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from .models import Article, ArticleCategory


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
