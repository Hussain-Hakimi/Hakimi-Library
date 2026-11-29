from django.test import TestCase
from django.urls import reverse
from .models import User


class AuthenticationApiTests(TestCase):
    def test_registration_assigns_member_role_and_creates_session(self):
        response = self.client.post(reverse("register"), {"username": "reader", "email": "reader@example.com", "password": "a-secure-password"}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["role"], User.Role.MEMBER)
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    def test_suspended_user_cannot_log_in(self):
        user = User.objects.create_user(username="suspended", password="a-secure-password", is_suspended=True)
        response = self.client.post(reverse("login"), {"username": user.username, "password": "a-secure-password"}, content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_profile_rejects_anonymous_requests(self):
        self.assertEqual(self.client.get(reverse("profile")).status_code, 403)
