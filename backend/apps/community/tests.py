from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User
from apps.catalog.models import Book
from .models import Review


class ReviewApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="reader", password="a-secure-password")
        self.book = Book.objects.create(title="Reviewable", slug="reviewable")
        self.client.force_login(self.user)

    def test_member_can_create_only_one_review_per_book(self):
        url = reverse("reviews", kwargs={"slug": self.book.slug})
        first = self.client.post(url, {"rating": 5, "body": "An insightful and carefully written book."}, content_type="application/json")
        second = self.client.post(url, {"rating": 4, "body": "A duplicate review should not be accepted."}, content_type="application/json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 409)
        self.assertEqual(Review.objects.count(), 1)
