from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("catalog", "0002_category_bilingual_labels")]

    operations = [
        migrations.AlterField(
            model_name="author",
            name="slug",
            field=models.SlugField(allow_unicode=True, max_length=280, unique=True),
        ),
        migrations.AlterField(
            model_name="category",
            name="slug",
            field=models.SlugField(allow_unicode=True, max_length=140, unique=True),
        ),
        migrations.AlterField(
            model_name="book",
            name="slug",
            field=models.SlugField(allow_unicode=True, max_length=540, unique=True),
        ),
    ]
