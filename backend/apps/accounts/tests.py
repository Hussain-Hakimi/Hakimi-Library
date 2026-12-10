from django.test import Client, TestCase
from django.urls import reverse
from .models import User


class AuthenticationApiTests(TestCase):
    def test_registration_assigns_member_role_and_creates_session(self):
        response = self.client.post(reverse("register"), {"username": "reader", "email": "reader@example.com", "password": "a-secure-password"}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["role"], User.Role.MEMBER)
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    def test_registration_rejects_numeric_password(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "numeric-reader",
                "email": "numeric@example.com",
                "password": "123456789012",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.json())

    def test_suspended_user_cannot_log_in(self):
        user = User.objects.create_user(username="suspended", password="a-secure-password", is_suspended=True)
        response = self.client.post(reverse("login"), {"username": user.username, "password": "a-secure-password"}, content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_profile_rejects_anonymous_requests(self):
        self.assertEqual(self.client.get(reverse("profile")).status_code, 403)

    def test_django_superuser_is_exposed_as_super_admin_without_rewriting_role(self):
        user = User.objects.create_superuser(
            username="root-admin",
            email="root@example.com",
            password="a-secure-password",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("profile"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], User.Role.SUPER_ADMIN)
        self.assertEqual(user.role, User.Role.MEMBER)

    def test_csrf_endpoint_returns_token_and_sets_cookie(self):
        client = Client(enforce_csrf_checks=True)

        response = client.get(reverse("csrf"))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["csrfToken"])
        self.assertIn("csrftoken", response.cookies)
        self.assertTrue(response.cookies["csrftoken"]["httponly"])

    def test_login_rejects_requests_without_csrf_token(self):
        user = User.objects.create_user(username="csrf-reader", password="a-secure-password")
        client = Client(enforce_csrf_checks=True)

        response = client.post(
            reverse("login"),
            {"username": user.username, "password": "a-secure-password"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_login_accepts_csrf_token_returned_by_csrf_endpoint(self):
        user = User.objects.create_user(username="csrf-reader", password="a-secure-password")
        client = Client(enforce_csrf_checks=True)
        csrf_response = client.get(reverse("csrf"))
        token = csrf_response.json()["csrfToken"]

        response = client.post(
            reverse("login"),
            {"username": user.username, "password": "a-secure-password"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(client.get(reverse("profile")).status_code, 200)

    def test_password_change_keeps_the_current_session(self):
        user = User.objects.create_user(username="password-reader", password="a-secure-password")
        self.client.force_login(user)

        response = self.client.post(
            reverse("password-change"),
            {
                "current_password": "a-secure-password",
                "new_password": "BlueOrchidBridge!72",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    def test_password_change_rejects_numeric_password(self):
        user = User.objects.create_user(username="password-reader", password="a-secure-password")
        self.client.force_login(user)

        response = self.client.post(
            reverse("password-change"),
            {
                "current_password": "a-secure-password",
                "new_password": "123456789012",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("new_password", response.json())

    def test_authenticated_logout_requires_csrf_token(self):
        user = User.objects.create_user(username="logout-reader", password="a-secure-password")
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)

        rejected = client.post(reverse("logout"))
        self.assertEqual(rejected.status_code, 403)

        csrf_response = client.get(reverse("csrf"))
        token = csrf_response.json()["csrfToken"]
        accepted = client.post(reverse("logout"), HTTP_X_CSRFTOKEN=token)

        self.assertEqual(accepted.status_code, 204)
