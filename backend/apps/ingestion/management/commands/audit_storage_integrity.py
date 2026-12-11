from django.core.management.base import BaseCommand

from apps.articles.models import ArticleMedia
from apps.articles.storage import article_object_sha256
from apps.ingestion.models import BookAsset, BookFile
from apps.ingestion.storage import sha256_object


class Command(BaseCommand):
    help = (
        "Recalculate SHA-256 for verified PDFs, book assets, and article images. "
        "Dry-run by default; --apply fills missing hashes but never overwrites mismatches."
    )

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        apply_changes = options["apply"]
        checked = backfilled = mismatches = errors = 0

        sources = (
            (
                "PDF",
                BookFile.objects.filter(status=BookFile.UploadStatus.VERIFIED).iterator(),
                sha256_object,
            ),
            (
                "book asset",
                BookAsset.objects.filter(status=BookAsset.Status.VERIFIED).iterator(),
                sha256_object,
            ),
            (
                "article image",
                ArticleMedia.objects.filter(verified=True).iterator(),
                article_object_sha256,
            ),
        )

        for label, records, checksum_function in sources:
            for record in records:
                checked += 1
                try:
                    actual = checksum_function(record.storage_key)
                except Exception as exc:
                    errors += 1
                    self.stderr.write(
                        f"ERROR {label} record {record.pk}: "
                        f"could not calculate SHA-256 ({type(exc).__name__})."
                    )
                    continue

                if not record.sha256:
                    self.stdout.write(
                        f"{'BACKFILL' if apply_changes else 'WOULD BACKFILL'} "
                        f"{label} record {record.pk}: {actual}."
                    )
                    if apply_changes:
                        record.sha256 = actual
                        record.save(update_fields=("sha256",))
                    backfilled += 1
                elif record.sha256 != actual:
                    mismatches += 1
                    self.stderr.write(
                        f"MISMATCH {label} record {record.pk}: stored SHA-256 "
                        f"does not match the current object. No value was overwritten."
                    )

        mode = "Applied" if apply_changes else "Dry run"
        summary = (
            f"{mode}: checked={checked}, backfilled={backfilled}, "
            f"mismatches={mismatches}, errors={errors}."
        )
        if mismatches or errors:
            self.stderr.write(self.style.WARNING(summary))
        else:
            self.stdout.write(self.style.SUCCESS(summary))
