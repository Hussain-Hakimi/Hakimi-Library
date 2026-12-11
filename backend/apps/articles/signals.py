from django.db import transaction
from django.db.models.signals import post_delete, pre_delete
from django.dispatch import receiver

from .models import Article, PendingStorageDeletion
from .services import process_pending_storage_deletions


@receiver(pre_delete, sender=Article)
def queue_article_media_deletions(sender, instance, using, **kwargs):
    """Persist cleanup work before cascading ArticleMedia rows are removed."""
    keys = set(
        instance.media.using(using).values_list("storage_key", flat=True)
    )
    if instance.cover_image_key:
        keys.add(instance.cover_image_key)

    for key in keys:
        if key.startswith(("articles/covers/", "articles/inline/")):
            PendingStorageDeletion.objects.using(using).get_or_create(
                storage_key=key
            )


@receiver(post_delete, sender=Article)
def process_article_media_deletions_after_commit(sender, instance, using, **kwargs):
    """Delete objects after the DB transaction commits; failures stay queued."""
    transaction.on_commit(process_pending_storage_deletions, using=using)
