from django.db import migrations, models
import django.db.models.deletion


def copy_primary_categories(apps, schema_editor):
    Article = apps.get_model("articles", "Article")
    through = Article.categories.through
    rows = [
        through(article_id=article_id, articlecategory_id=category_id)
        for article_id, category_id in Article.objects.values_list("id", "category_id").iterator()
        if category_id is not None
    ]
    through.objects.bulk_create(rows, ignore_conflicts=True, batch_size=1000)


class Migration(migrations.Migration):
    dependencies = [
        ("articles", "0004_media_sha256_pending_storage_deletion"),
    ]

    operations = [
        migrations.AddField(
            model_name="article",
            name="categories",
            field=models.ManyToManyField(blank=True, related_name="categorized_articles", to="articles.articlecategory"),
        ),
        migrations.RunPython(copy_primary_categories, migrations.RunPython.noop),
    ]
