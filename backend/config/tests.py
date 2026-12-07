from django.contrib import admin
from django.conf import settings as django_settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .settings import validate_production_environment


class HealthCheckTests(TestCase):
    def test_health_check_is_public_and_reports_ok(self):
        response = self.client.get(reverse("health-check"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_health_check_bypasses_https_redirect_but_other_paths_do_not(self):
        health_response = self.client.get(
            reverse("health-check"),
            HTTP_HOST="healthcheck.railway.app",
        )
        regular_response = self.client.get("/", HTTP_HOST="localhost")

        self.assertEqual(health_response.status_code, 200)
        self.assertEqual(regular_response.status_code, 301)


class ProductionEnvironmentTests(SimpleTestCase):
    def setUp(self):
        self.environment = {
            "DJANGO_SECRET_KEY": "a-long-random-production-secret-with-more-than-fifty-characters",
            "DATABASE_URL": "postgresql://app:password@db.example.invalid:5432/library",
            "DJANGO_ALLOWED_HOSTS": "api.example.invalid",
            "DJANGO_CORS_ALLOWED_ORIGINS": "https://library.example.invalid",
            "DJANGO_CSRF_TRUSTED_ORIGINS": "https://library.example.invalid",
            "DJANGO_EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "EMAIL_HOST": "smtp.example.invalid",
            "DEFAULT_FROM_EMAIL": "library@example.invalid",
        }

    def test_production_email_backend_must_not_write_to_console(self):
        self.environment["DJANGO_EMAIL_BACKEND"] = (
            "django.core.mail.backends.console.EmailBackend"
        )

        with self.assertRaisesMessage(ImproperlyConfigured, "real email backend"):
            validate_production_environment(self.environment)

    def test_production_requires_postgresql_and_https_origins(self):
        self.environment["DATABASE_URL"] = "sqlite:///db.sqlite3"

        with self.assertRaisesMessage(ImproperlyConfigured, "PostgreSQL"):
            validate_production_environment(self.environment)

    def test_production_requires_smtp_host_for_smtp_backend(self):
        del self.environment["EMAIL_HOST"]

        with self.assertRaisesMessage(ImproperlyConfigured, "EMAIL_HOST"):
            validate_production_environment(self.environment)

    def test_production_rejects_malformed_frontend_origins(self):
        self.environment["DJANGO_CORS_ALLOWED_ORIGINS"] = (
            "https://library.example.invalid/path"
        )

        with self.assertRaisesMessage(ImproperlyConfigured, "HTTPS origins"):
            validate_production_environment(self.environment)

    def test_production_rejects_conflicting_smtp_transport_modes(self):
        self.environment["EMAIL_USE_SSL"] = "True"

        with self.assertRaisesMessage(ImproperlyConfigured, "cannot both be enabled"):
            validate_production_environment(self.environment)

    def test_production_accepts_configured_postgresql_and_smtp(self):
        validate_production_environment(self.environment)


class RailwayHealthCheckTests(SimpleTestCase):
    def test_railway_health_check_host_is_allowed(self):
        self.assertIn("healthcheck.railway.app", django_settings.ALLOWED_HOSTS)


class DjangoAdminBrandingTests(SimpleTestCase):
    def test_admin_is_english_and_uses_bargdanesh_branding(self):
        self.assertEqual(django_settings.LANGUAGE_CODE, "en-us")
        self.assertEqual(admin.site.site_header, "BargDanesh Administration")
        self.assertEqual(admin.site.site_title, "BargDanesh Administration")
        self.assertEqual(admin.site.index_title, "Administration")
        self.assertNotIn(
            "django.middleware.locale.LocaleMiddleware",
            django_settings.MIDDLEWARE,
        )
