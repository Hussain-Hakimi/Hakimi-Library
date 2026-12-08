from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("articles", "0002_alter_article_cover_image_url_articlemedia")]

    operations = [
        migrations.AddField(model_name="articlecategory", name="name_en", field=models.CharField(blank=True, max_length=120)),
        migrations.AddField(model_name="articlecategory", name="name_fa", field=models.CharField(blank=True, max_length=120)),
        migrations.AddField(model_name="articlecategory", name="description_en", field=models.TextField(blank=True)),
        migrations.AddField(model_name="articlecategory", name="description_fa", field=models.TextField(blank=True)),
    ]
