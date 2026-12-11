from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("sg_app", "0022_merge_otpuser_into_user"),
        ("song", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.DeleteModel(name="Song"),
                migrations.DeleteModel(name="Artist"),
            ],
        ),
    ]
