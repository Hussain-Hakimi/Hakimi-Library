import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("catalog", "0004_bilingual_book_and_rights_metadata"),
        ("ingestion", "0003_book_upload_session"),
    ]

    operations = [
        migrations.CreateModel(
            name="BookAsset",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("storage_key", models.CharField(max_length=700, unique=True)),
                ("original_filename", models.CharField(max_length=255)),
                ("content_type", models.CharField(max_length=100)),
                ("size_bytes", models.PositiveBigIntegerField()),
                ("sha256", models.CharField(blank=True, db_index=True, max_length=64)),
                ("kind", models.CharField(choices=[("cover", "Cover image"), ("rights_evidence", "Rights evidence")], db_index=True, max_length=20)),
                ("status", models.CharField(choices=[("created", "Created"), ("uploading", "Uploading"), ("verified", "Verified"), ("failed", "Failed")], db_index=True, default="created", max_length=16)),
                ("failure_reason", models.CharField(blank=True, max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("verified_at", models.DateTimeField(blank=True, null=True)),
                ("book", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="assets", to="catalog.book")),
                ("session", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="assets", to="ingestion.bookuploadsession")),
                ("uploaded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="uploaded_book_assets", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ("-created_at",),
                "indexes": [models.Index(fields=["session", "kind", "status"], name="book_asset_session_idx")],
            },
        ),
    ]
