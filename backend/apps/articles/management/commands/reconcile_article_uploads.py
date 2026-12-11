from datetime import timedelta

from botocore.exceptions import ClientError
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.articles.models import ArticleMedia
from apps.articles.storage import (
    article_object_prefix,
    article_object_sha256,
    article_object_signature,
    delete_article_object,
    head_article_object,
    image_type_matches,
)

MAX_IMAGE_BYTES = 10 * 1024 * 1024
MISSING_CODES = {"404", "NoSuchKey", "NotFound"}


class Command(BaseCommand):
    help = (
        "Reconcile old unverified article image uploads. Dry-run by default; "
        "--apply recovers valid images and removes stale invalid/missing media records."
    )

    def add_arguments(self, parser):
        parser.add_argument("--older-than-hours", type=int, default=24)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(
            hours=max(1, options["older_than_hours"])
        )
        queryset = ArticleMedia.objects.filter(
            verified=False,
            created_at__lt=cutoff,
        ).order_by("created_at")

        checked = recovered = removable = skipped = 0
        apply_changes = options["apply"]
        for media in queryset.iterator():
            checked += 1
            object_exists = False
            try:
                metadata = head_article_object(media.storage_key)
                object_exists = True
                signature = article_object_signature(media.storage_key)
            except ClientError as exc:
                code = str(exc.response.get("Error", {}).get("Code", ""))
                if code not in MISSING_CODES:
                    self.stderr.write(
                        f"SKIP ArticleMedia {media.pk}: storage returned {code or 'an error'}."
                    )
                    skipped += 1
                    continue
                metadata = None
                signature = b""
            except Exception as exc:
                self.stderr.write(
                    f"SKIP ArticleMedia {media.pk}: storage could not be inspected ({type(exc).__name__})."
                )
                skipped += 1
                continue

            if metadata is not None:
                size = metadata.get("ContentLength", 0)
                valid = (
                    article_object_prefix(media.storage_key)
                    and 0 < size <= MAX_IMAGE_BYTES
                    and size == media.size_bytes
                    and metadata.get("ContentType") == media.content_type
                    and image_type_matches(media.content_type, signature)
                )
                if valid:
                    try:
                        checksum = article_object_sha256(media.storage_key)
                    except Exception as exc:
                        self.stderr.write(
                            f"SKIP ArticleMedia {media.pk}: checksum failed ({type(exc).__name__})."
                        )
                        skipped += 1
                        continue
                    self.stdout.write(
                        f"{'RECOVER' if apply_changes else 'WOULD RECOVER'} "
                        f"ArticleMedia {media.pk}: valid image, SHA-256 {checksum}."
                    )
                    if apply_changes:
                        media.verified = True
                        media.sha256 = checksum
                        media.save(update_fields=("verified", "sha256"))
                    recovered += 1
                    continue

            action = "REMOVE" if apply_changes else "WOULD REMOVE"
            self.stdout.write(
                f"{action} stale ArticleMedia {media.pk}: "
                f"{'invalid object' if object_exists else 'object missing'}."
            )
            if apply_changes:
                if object_exists:
                    if not article_object_prefix(media.storage_key):
                        self.stderr.write(
                            f"SKIP ArticleMedia {media.pk}: refusing to delete an object outside article media prefixes."
                        )
                        skipped += 1
                        continue
                    try:
                        delete_article_object(media.storage_key)
                    except Exception as exc:
                        self.stderr.write(
                            f"SKIP ArticleMedia {media.pk}: object deletion failed ({type(exc).__name__})."
                        )
                        skipped += 1
                        continue
                media.delete()
            removable += 1

        mode = "Applied" if apply_changes else "Dry run"
        self.stdout.write(
            self.style.SUCCESS(
                f"{mode}: checked={checked}, recovered={recovered}, "
                f"stale_records={removable}, skipped={skipped}."
            )
        )
