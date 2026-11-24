from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('apps_accounts', '0022_users_assigned_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='users',
            name='is_available',
            field=models.BooleanField(db_index=True, default=True),
        ),
    ]
