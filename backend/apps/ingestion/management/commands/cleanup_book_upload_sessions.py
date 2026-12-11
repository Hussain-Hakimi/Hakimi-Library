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
        for session in sessions.iterator():
            checked += 1
            if not options["apply"]:
                continue
            # Only delete keys created by this feature; never touch finalized book keys.
            if not session.storage_key.startswith("book-staging/"):
                errors += 1
                self.stderr.write(f"Refusing unexpected storage key for session {session.pk}.")
                continue
            try:
                for asset in session.assets.all():
                    if not asset_key_is_valid(asset.storage_key):
                        errors += 1
                        self.stderr.write(f"Refusing unexpected asset storage key for session {session.pk}.")
                        continue
                    delete_object(asset.storage_key)
                delete_object(session.storage_key)
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code not in {"404", "NoSuchKey", "NotFound"}:
                    errors += 1
                    self.stderr.write(f"Could not delete staging object for session {session.pk}.")
                    continue
            except (BotoCoreError, ImproperlyConfigured):
                errors += 1
                self.stderr.write(f"Storage unavailable for session {session.pk}; it was retained.")
                continue
            session.delete()
            deleted += 1
        mode = "Applied" if options["apply"] else "Dry run"
        self.stdout.write(f"{mode}: checked={checked}, deleted={deleted}, errors={errors}.")
