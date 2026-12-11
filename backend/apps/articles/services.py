import logging

from .models import PendingStorageDeletion
from .storage import delete_article_object, delete_media_object

logger = logging.getLogger(__name__)


def process_pending_storage_deletions(limit: int = 100) -> dict:
    """Try queued object deletions; failed objects remain queued for retry."""
    deleted = 0
    failed = 0
    for item in PendingStorageDeletion.objects.order_by("created_at")[:limit]:
        try:
            if item.storage_key.startswith("book-assets/"):
                delete_media_object(item.storage_key)
            else:
                delete_article_object(item.storage_key)
        except Exception as exc:  # Keep the durable queue entry for a later retry.
            item.attempts += 1
            item.last_error = str(exc)[:4000]
            item.save(update_fields=("attempts", "last_error", "updated_at"))
            logger.exception("Could not delete queued article object %s", item.storage_key)
            failed += 1
        else:
            item.delete()
            deleted += 1
    return {"deleted": deleted, "failed": failed}
