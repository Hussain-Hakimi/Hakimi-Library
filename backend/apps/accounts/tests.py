from unittest.mock import patch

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


class GoogleAuthenticationApiTests(TestCase):
    @patch("apps.accounts.views.verify_google_credential")
    def test_google_registration_creates_a_member_and_session(self, verify):
        verify.return_value = {
            "sub": "google-reader-001",
            "email": "google.reader@example.com",
            "email_verified": True,
            "given_name": "Google",
            "family_name": "Reader",
        }

        response = self.client.post(
            reverse("google-login"),
            {"credential": "mock-google-token"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(google_sub="google-reader-001")
        self.assertEqual(user.role, User.Role.MEMBER)
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.email, "google.reader@example.com")
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    @patch("apps.accounts.views.verify_google_credential")
    def test_google_login_does_not_auto_link_an_existing_email(self, verify):
        existing = User.objects.create_user(
            username="existing-reader",
            email="reader@example.com",
            password="a-secure-password",
        )
        verify.return_value = {
            "sub": "google-existing-001",
            "email": "reader@example.com",
            "email_verified": True,
        }

        response = self.client.post(
            reverse("google-login"),
            {"credential": "mock-google-token"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 409)
        existing.refresh_from_db()
        self.assertIsNone(existing.google_sub)

    @patch("apps.accounts.views.verify_google_credential")
    def test_google_login_authenticates_an_already_linked_account(self, verify):
        user = User.objects.create_user(
            username="linked-reader",
            email="linked@example.com",
            password="a-secure-password",
            google_sub="google-linked-001",
        )
        verify.return_value = {
            "sub": "google-linked-001",
            "email": "linked@example.com",
            "email_verified": True,
        }

        response = self.client.post(
            reverse("google-login"),
            {"credential": "mock-google-token"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], user.username)
        self.assertTrue(response.json()["google_linked"])
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    @patch("apps.accounts.views.verify_google_credential")
    def test_google_login_rejects_suspended_accounts(self, verify):
        user = User.objects.create_user(
            username="suspended-google",
            email="suspended@example.com",
            password=None,
            is_suspended=True,
            google_sub="google-suspended-001",
        )
        verify.return_value = {
            "sub": "google-suspended-001",
            "email": "suspended@example.com",
            "email_verified": True,
        }

        response = self.client.post(
            reverse("google-login"),
            {"credential": "mock-google-token"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    @patch("apps.accounts.views.verify_google_credential")
    def test_authenticated_user_can_link_google_with_matching_verified_email(self, verify):
        user = User.objects.create_user(
            username="link-me",
            email="link-me@example.com",
            password="a-secure-password",
        )
        self.client.force_login(user)
        verify.return_value = {
            "sub": "google-link-001",
            "email": "link-me@example.com",
            "email_verified": True,
        }

        response = self.client.post(
            reverse("google-link"),
            {"credential": "mock-google-token"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.google_sub, "google-link-001")
        self.assertTrue(response.json()["google_linked"])

    @patch("apps.accounts.views.verify_google_credential")
    def test_google_link_rejects_a_different_email(self, verify):
        user = User.objects.create_user(
            username="link-me",
            email="account@example.com",
            password="a-secure-password",
        )
        self.client.force_login(user)
        verify.return_value = {
            "sub": "google-other-email",
            "email": "different@example.com",
            "email_verified": True,
        }

        response = self.client.post(
            reverse("google-link"),
            {"credential": "mock-google-token"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        user.refresh_from_db()
        self.assertIsNone(user.google_sub)

    @patch("apps.accounts.views.verify_google_credential")
    def test_google_link_rejects_an_identity_linked_to_another_user(self, verify):
        current = User.objects.create_user(
            username="current-reader",
            email="current@example.com",
            password="a-secure-password",
        )
        User.objects.create_user(
            username="other-reader",
            email="other@example.com",
            password="a-secure-password",
            google_sub="google-already-used",
        )
        self.client.force_login(current)
        verify.return_value = {
            "sub": "google-already-used",
            "email": "current@example.com",
            "email_verified": True,
        }

        response = self.client.post(
            reverse("google-link"),
            {"credential": "mock-google-token"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 409)
        current.refresh_from_db()
        self.assertIsNone(current.google_sub)
