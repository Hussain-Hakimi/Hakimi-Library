# Generated for the PDF-first book publishing workflow.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("catalog", "0001_initial"),
        ("ingestion", "0002_alter_bulkimportitem_row_number"),
    ]

    operations = [
        migrations.CreateModel(
            name="BookUploadSession",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("storage_key", models.CharField(max_length=700, unique=True)),
                ("original_filename", models.CharField(max_length=255)),
                ("size_bytes", models.PositiveBigIntegerField()),
                ("sha256", models.CharField(blank=True, max_length=64)),
                ("status", models.CharField(choices=[("created", "Created"), ("uploading", "Uploading"), ("verified", "Verified"), ("finalized", "Finalized"), ("failed", "Failed")], db_index=True, default="created", max_length=16)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("failure_reason", models.CharField(blank=True, max_length=500)),
                ("expires_at", models.DateTimeField(db_index=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("verified_at", models.DateTimeField(blank=True, null=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="book_upload_sessions", to=settings.AUTH_USER_MODEL)),
                ("finalized_book", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="upload_session", to="catalog.book")),
            ],
            options={
                "indexes": [models.Index(fields=["status", "expires_at"], name="book_session_expiry_idx")],
            },
        ),
    ]
