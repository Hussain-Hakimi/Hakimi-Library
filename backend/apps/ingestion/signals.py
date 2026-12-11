from django.db.models.signals import pre_delete
from django.dispatch import receiver

from apps.articles.models import PendingStorageDeletion
from .models import BookAsset


@receiver(pre_delete, sender=BookAsset)
def queue_book_asset_storage_deletion(sender, instance, using, **kwargs):
    # Book-linked assets need durable deletion after a book is removed.
    # Expired session assets are deleted directly by cleanup_book_upload_sessions.
    if instance.book_id and instance.storage_key.startswith("book-assets/"):
        PendingStorageDeletion.objects.using(using).get_or_create(
            storage_key=instance.storage_key
        )
