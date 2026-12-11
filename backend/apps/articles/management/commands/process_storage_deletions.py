from django.core.management.base import BaseCommand

from apps.articles.services import process_pending_storage_deletions


class Command(BaseCommand):
    help = (
        "Retry queued Tigris article-image deletions. Failed items remain queued; "
        "no database or storage records are discarded on failure."
    )

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        result = process_pending_storage_deletions(limit=max(1, options["limit"]))
        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted: {result['deleted']}; still pending: {result['failed']}."
            )
        )
