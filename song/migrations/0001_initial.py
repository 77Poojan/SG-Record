from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("sg_app", "0022_merge_otpuser_into_user"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="Artist",
                    fields=[
                        (
                            "id",
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name="ID",
                            ),
                        ),
                        ("name", models.CharField(max_length=50)),
                        (
                            "artist_rating",
                            models.DecimalField(
                                decimal_places=1,
                                default=0,
                                max_digits=9,
                            ),
                        ),
                    ],
                    options={"db_table": "sg_app_artist"},
                ),
                migrations.CreateModel(
                    name="Song",
                    fields=[
                        (
                            "id",
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name="ID",
                            ),
                        ),
                        ("title", models.CharField(max_length=255)),
                        ("song_file", models.FileField(upload_to="")),
                        (
                            "song_rating",
                            models.DecimalField(
                                decimal_places=1,
                                default=0,
                                max_digits=9,
                            ),
                        ),
                        ("song_verified", models.BooleanField(default=False)),
                        ("created_at", models.DateField(auto_now_add=True)),
                        ("updated_at", models.DateField(auto_now=True)),
                        (
                            "artist",
                            models.ForeignKey(
                                blank=True,
                                null=True,
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="creator",
                                to="song.artist",
                            ),
                        ),
                        (
                            "created_by",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="added_by",
                                to="sg_app.user",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "sg_app_song",
                        "ordering": ("-created_at",),
                        "permissions": (
                            ("access_song", "Can list and get song"),
                            ("modify_song", "Can create, update and delete song"),
                        ),
                        "default_permissions": (),
                        "unique_together": {("id", "title")},
                    },
                ),
            ],
        ),
    ]
