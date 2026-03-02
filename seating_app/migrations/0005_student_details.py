from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("seating_app", "0004_teacher"),
    ]

    operations = [
        migrations.AddField(
            model_name='student',
            name='admission_number',
            field=models.CharField(max_length=50, blank=True),
        ),
        migrations.AddField(
            model_name='student',
            name='class_roll_number',
            field=models.CharField(max_length=50, blank=True),
        ),
        migrations.AddField(
            model_name='student',
            name='sem',
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='student',
            name='elective_chosen',
            field=models.CharField(max_length=200, blank=True),
        ),
        migrations.AddField(
            model_name='student',
            name='dob',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='student',
            name='other_details',
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name='student',
            name='name',
            field=models.CharField(max_length=150),
        ),
        migrations.AlterField(
            model_name='student',
            name='department',
            field=models.CharField(max_length=100, blank=True),
        ),
        migrations.AlterField(
            model_name='student',
            name='subject',
            field=models.CharField(max_length=100, blank=True),
        ),
        migrations.AlterField(
            model_name='student',
            name='year',
            field=models.IntegerField(blank=True, null=True),
        ),
    ]
