"""Song and artist models."""

from django.db import models


class Artist(models.Model):
    """Artist profile associated with songs."""

    name = models.CharField(max_length=50)
    artist_rating = models.DecimalField(
        max_digits=9,
        default=0,
        decimal_places=1,
    )

    class Meta:
        db_table = "sg_app_artist"

    def __str__(self):
        return self.name


class Song(models.Model):
    """Audio recording uploaded by a user."""

    title = models.CharField(max_length=255)
    artist = models.ForeignKey(
        Artist,
        on_delete=models.CASCADE,
        related_name="creator",
        null=True,
        blank=True,
    )
    song_file = models.FileField()
    song_rating = models.DecimalField(
        max_digits=9,
        default=0,
        decimal_places=1,
    )
    song_verified = models.BooleanField(default=False)
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)
    created_by = models.ForeignKey(
        "sg_app.User",
        on_delete=models.CASCADE,
        related_name="added_by",
    )

    class Meta:
        db_table = "sg_app_song"
        unique_together = (
            "id",
            "title",
        )
        default_permissions = ()
        permissions = (
            ("access_song", "Can list and get song"),
            ("modify_song", "Can create, update and delete song"),
        )
        ordering = ("-created_at",)

    def __str__(self):
        return self.title
