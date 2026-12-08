from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]

    operations = [
        migrations.AddField(model_name="category", name="name_en", field=models.CharField(blank=True, max_length=120)),
        migrations.AddField(model_name="category", name="name_fa", field=models.CharField(blank=True, max_length=120)),
        migrations.AddField(model_name="category", name="description_en", field=models.TextField(blank=True)),
        migrations.AddField(model_name="category", name="description_fa", field=models.TextField(blank=True)),
    ]
