from django.conf import settings
from django.db import migrations, models
import django.core.validators
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL), ("catalog", "0001_initial")]
    operations = [
        migrations.CreateModel(name="Favorite", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("created_at", models.DateTimeField(auto_now_add=True)), ("book", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="favorited_by", to="catalog.book")), ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="favorites", to=settings.AUTH_USER_MODEL))], options={"ordering": ("-created_at",)}),
        migrations.CreateModel(name="ReadingHistory", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("first_opened_at", models.DateTimeField(auto_now_add=True)), ("last_opened_at", models.DateTimeField(auto_now=True)), ("book", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reading_history", to="catalog.book")), ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reading_history", to=settings.AUTH_USER_MODEL))], options={"ordering": ("-last_opened_at",)}),
        migrations.CreateModel(name="ReadingProgress", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("current_page", models.PositiveIntegerField(default=1, validators=[django.core.validators.MinValueValidator(1)])), ("total_pages", models.PositiveIntegerField(blank=True, null=True, validators=[django.core.validators.MinValueValidator(1)])), ("percent_complete", models.DecimalField(decimal_places=2, default=0, max_digits=5, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)])), ("updated_at", models.DateTimeField(auto_now=True)), ("book", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reading_progress", to="catalog.book")), ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reading_progress", to=settings.AUTH_USER_MODEL))], options={"ordering": ("-updated_at",)}),
        migrations.AddConstraint(model_name="favorite", constraint=models.UniqueConstraint(fields=("user", "book"), name="unique_user_favorite")),
        migrations.AddConstraint(model_name="readinghistory", constraint=models.UniqueConstraint(fields=("user", "book"), name="unique_user_book_history")),
        migrations.AddConstraint(model_name="readingprogress", constraint=models.UniqueConstraint(fields=("user", "book"), name="unique_user_book_progress")),
    ]
