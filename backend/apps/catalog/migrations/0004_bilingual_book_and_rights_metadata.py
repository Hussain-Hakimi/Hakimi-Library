import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("catalog", "0003_unicode_catalog_slugs"),
    ]

    operations = [
        migrations.AlterField("book", "cover_image_url", models.CharField(blank=True, max_length=1000)),
        migrations.AddField("author", "name_en", models.CharField(blank=True, db_index=True, max_length=255)),
        migrations.AddField("author", "name_fa", models.CharField(blank=True, db_index=True, max_length=255)),
        migrations.AddField("book", "title_en", models.CharField(blank=True, db_index=True, max_length=500)),
        migrations.AddField("book", "title_fa", models.CharField(blank=True, db_index=True, max_length=500)),
        migrations.AddField("book", "original_title", models.CharField(blank=True, max_length=500)),
        migrations.AddField("book", "original_language", models.CharField(blank=True, max_length=12)),
        migrations.AddField("book", "short_description", models.CharField(blank=True, max_length=1000)),
        migrations.AddField("book", "edition", models.CharField(blank=True, max_length=120)),
        migrations.AddField("book", "isbn10", models.CharField(blank=True, db_index=True, max_length=10)),
        migrations.AddField("book", "isbn13", models.CharField(blank=True, db_index=True, max_length=13)),
        migrations.AddField("book", "page_count", models.PositiveIntegerField(blank=True, null=True)),
        migrations.AddField("book", "keywords", models.JSONField(blank=True, default=list)),
        migrations.AddField("book", "cover_image_key", models.CharField(blank=True, max_length=700)),
        migrations.AddField("book", "source_of_pdf", models.CharField(blank=True, max_length=500)),
        migrations.AddField("book", "rights_holder", models.CharField(blank=True, max_length=500)),
        migrations.AddField("book", "permission_source", models.CharField(blank=True, max_length=500)),
        migrations.AddField("book", "license_name", models.CharField(blank=True, max_length=255)),
        migrations.AddField("book", "distribution_permission", models.CharField(choices=[("unknown", "Unknown"), ("pending", "Pending"), ("granted", "Granted"), ("not_granted", "Not granted"), ("not_required", "Not required")], db_index=True, default="unknown", max_length=20)),
        migrations.AddField("book", "rights_review_notes", models.TextField(blank=True)),
        migrations.AddField("book", "uploaded_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="uploaded_books", to=settings.AUTH_USER_MODEL)),
        migrations.AddField("book", "reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reviewed_books", to=settings.AUTH_USER_MODEL)),
        migrations.AddField("book", "reviewed_at", models.DateTimeField(blank=True, null=True)),
        migrations.AddField("book", "published_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="published_books", to=settings.AUTH_USER_MODEL)),
        migrations.AddField("book", "published_at", models.DateTimeField(blank=True, null=True)),
        migrations.AlterField("book", "language", models.CharField(choices=[("fa", "Persian / Dari"), ("en", "English"), ("ar", "Arabic"), ("multi", "Multilingual"), ("other", "Other")], db_index=True, default="fa", max_length=12)),
        migrations.AlterField("book", "rights_review_status", models.CharField(choices=[("pending", "Pending review"), ("approved", "Approved"), ("rejected", "Rejected"), ("needs_information", "Needs more information")], db_index=True, default="pending", max_length=24)),
    ]
