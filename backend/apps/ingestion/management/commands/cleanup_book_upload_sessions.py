from botocore.exceptions import ClientError, BotoCoreError
from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.ingestion.models import BookUploadSession
from apps.ingestion.storage import asset_key_is_valid
from apps.ingestion.storage import delete_object


class Command(BaseCommand):
    help = "Remove expired, unfinalized PDF-first upload sessions and their staging objects."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Actually delete expired staging objects and session rows.")

    def handle(self, *args, **options):
        sessions = BookUploadSession.objects.filter(
            expires_at__lte=timezone.now()
        ).exclude(status=BookUploadSession.Status.FINALIZED)
        checked = deleted = errors = 0

        def delete_if_present(key):
            try:
                delete_object(key)
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code not in {"404", "NoSuchKey", "NotFound"}:
                    raise

        for session in sessions.iterator():
            checked += 1
            if not options["apply"]:
                continue
            if not session.storage_key.startswith("book-staging/"):
                errors += 1
                self.stderr.write(f"Refusing unexpected storage key for session {session.pk}.")
                continue
            try:
                for asset in session.assets.all():
                    if not asset_key_is_valid(asset.storage_key):
                        raise ValueError("Refusing an asset outside the book-assets namespace.")
                    delete_if_present(asset.storage_key)
                delete_if_present(session.storage_key)
            except (ValueError, ClientError, BotoCoreError, ImproperlyConfigured):
                errors += 1
                self.stderr.write(f"Storage cleanup failed for session {session.pk}; its database records were retained.")
                continue
            session.delete()
            deleted += 1
        mode = "Applied" if options["apply"] else "Dry run"
        self.stdout.write(f"{mode}: checked={checked}, deleted={deleted}, errors={errors}.")
