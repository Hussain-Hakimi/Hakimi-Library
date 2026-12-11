from datetime import timedelta

from botocore.exceptions import BotoCoreError, ClientError
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.ingestion.models import BookFile
from apps.ingestion.storage import delete_object, head_object, pdf_signature, sha256_object

MAX_FILE_BYTES = 100 * 1024 * 1024
MISSING_CODES = {"404", "NoSuchKey", "NotFound"}


class Command(BaseCommand):
    help = (
        "Reconcile old pending/failed PDF uploads. Dry-run by default; pass --apply "
        "to mark valid files verified or remove stale invalid/missing upload records."
    )

    def add_arguments(self, parser):
        parser.add_argument("--older-than-hours", type=int, default=24)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(
            hours=max(1, options["older_than_hours"])
        )
        queryset = BookFile.objects.filter(
            status__in=(
                BookFile.UploadStatus.PENDING,
                BookFile.UploadStatus.UPLOADING,
                BookFile.UploadStatus.FAILED,
            ),
            created_at__lt=cutoff,
        ).order_by("created_at")

        checked = recovered = removable = skipped = 0
        apply_changes = options["apply"]
        for item in queryset.iterator():
            checked += 1
            object_exists = False
            try:
                metadata = head_object(item.storage_key)
                object_exists = True
                signature = pdf_signature(item.storage_key)
            except ClientError as exc:
                code = str(exc.response.get("Error", {}).get("Code", ""))
                if code not in MISSING_CODES:
                    self.stderr.write(
                        f"SKIP BookFile {item.pk}: storage returned {code or 'an error'}."
                    )
                    skipped += 1
                    continue
                metadata = None
                signature = b""
            except (BotoCoreError, Exception) as exc:
                self.stderr.write(
                    f"SKIP BookFile {item.pk}: storage could not be inspected ({type(exc).__name__})."
                )
                skipped += 1
                continue

            if metadata is not None:
                size = metadata.get("ContentLength", 0)
                valid = (
                    metadata.get("ContentType") == "application/pdf"
                    and 0 < size <= MAX_FILE_BYTES
                    and size == item.size_bytes
                    and signature.startswith(b"%PDF-")
                )
                if valid:
                    try:
                        checksum = sha256_object(item.storage_key)
                    except Exception as exc:
                        self.stderr.write(
                            f"SKIP BookFile {item.pk}: checksum failed ({type(exc).__name__})."
                        )
                        skipped += 1
                        continue
                    self.stdout.write(
                        f"{'RECOVER' if apply_changes else 'WOULD RECOVER'} "
                        f"BookFile {item.pk}: valid PDF, SHA-256 {checksum}."
                    )
                    if apply_changes:
                        item.status = BookFile.UploadStatus.VERIFIED
                        item.sha256 = checksum
                        item.size_bytes = size
                        item.verified_at = timezone.now()
                        item.failure_reason = ""
                        item.save(
                            update_fields=(
                                "status",
                                "sha256",
                                "size_bytes",
                                "verified_at",
                                "failure_reason",
                            )
                        )
                    recovered += 1
                    continue

            action = "REMOVE" if apply_changes else "WOULD REMOVE"
            self.stdout.write(
                f"{action} stale BookFile {item.pk}: "
                f"{'invalid object' if object_exists else 'object missing'}."
            )
            if apply_changes:
                if object_exists:
                    if not item.storage_key.startswith("books/"):
                        self.stderr.write(
                            f"SKIP BookFile {item.pk}: refusing to delete an object outside books/."
                        )
                        skipped += 1
                        continue
                    try:
                        delete_object(item.storage_key)
                    except Exception as exc:
                        self.stderr.write(
                            f"SKIP BookFile {item.pk}: object deletion failed ({type(exc).__name__})."
                        )
                        skipped += 1
                        continue
                item.delete()
            removable += 1

        mode = "Applied" if apply_changes else "Dry run"
        self.stdout.write(
            self.style.SUCCESS(
                f"{mode}: checked={checked}, recovered={recovered}, "
                f"stale_records={removable}, skipped={skipped}."
            )
        )
