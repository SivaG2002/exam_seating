from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('seating_app', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='classroom',
            name='num_students',
            field=models.IntegerField(default=0),
        ),
    ]
