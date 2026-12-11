# Read-only diagnostic: never print object-storage credential values.\nimport re
from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Print the configured object-storage endpoint and bucket identifier "
        "without revealing access keys or secret values."
    )

    def handle(self, *args, **options):
        endpoint = settings.OBJECT_STORAGE_ENDPOINT_URL.strip()
        bucket = settings.OBJECT_STORAGE_BUCKET.strip()
        parsed = urlsplit(endpoint if "://" in endpoint else f"https://{endpoint}")
        host = parsed.hostname or "(not configured)"
        valid_bucket = bool(
            re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket)
        )

        self.stdout.write(f"Endpoint host: {host}")
        self.stdout.write(f"Bucket identifier: {bucket or '(not configured)'}")
        self.stdout.write(f"Region: {settings.OBJECT_STORAGE_REGION}")
        self.stdout.write(
            f"Access key configured: {'yes' if settings.OBJECT_STORAGE_ACCESS_KEY_ID else 'no'}"
        )
        self.stdout.write(
            f"Secret configured: {'yes' if settings.OBJECT_STORAGE_SECRET_ACCESS_KEY else 'no'}"
        )

        if not endpoint or not bucket:
            self.stderr.write(
                self.style.ERROR("Object storage configuration is incomplete.")
            )
        elif not valid_bucket:
            self.stderr.write(
                self.style.WARNING(
                    "Bucket identifier is not a standard DNS-compatible S3 bucket name. "
                    "Check the exact bucket ID in the Tigris console; a display label "
                    "may contain spaces while the API bucket name cannot."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS("Object-storage settings are present and bucket syntax looks valid.")
            )
